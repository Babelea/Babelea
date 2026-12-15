//! `.bpack` v1 — zero-copy `mmap`-backed binary knowledge pack with
//! Block-Max WAND pruning, facet-mask cross-patch isolation, CSR
//! relation graphs, and sidecar `.btomb` tombstones.
//!
//! Layout (all little-endian, 64-byte aligned sections):
//! - Header (64B): magic `BPACK\0\x01\0`, version, tokenizer hash,
//!   counts, section directory count, FNV-1a checksum.
//! - Section directory: `num_sections * SectionEntry(24B)`.
//! - Sections:
//!   1. `FactMeta[]` (56B fixed stride, indexed by dense `u32` id)
//!   2. `TokenArena` (`[u32]` flat concatenation of all `TokenBlock`s)
//!   3. `TokenDict` + `TokenPostings` (128-doc blocks with delta varint + `block_max_score`)
//!   4. `WordDict` + `WordPostings` (same Block-Max format for ASCII word hashes)
//!   5. `EntityDict` + `EntityPostings` (same Block-Max format for entity surface hashes)
//!   6. `AliasCsr` (per-fact alias & predicate token sequences)
//!   7. `RelationCsr` (entity -> outgoing/incoming typed relation edges)
//!   8. `StringPool` (UTF-8 titles, source pack names, facet names)

use crate::fact::{fnv1a, Day, Fact, FactId, FactKind, RelationKind, TokenId};
use crate::index::Index;
use crate::retrieve::kind_weight;
use crate::store::Store;
use crate::tokenizer::Tokenizer;
use std::collections::{BinaryHeap, HashMap};
use std::fs::File;
use std::io::{self, Write};
use std::path::Path;

pub const BPACK_MAGIC: [u8; 8] = *b"BPACK\x00\x01\x00";
pub const BPACK_VERSION: u32 = 1;
pub const BLOCK_SIZE: usize = 128;

const SECTION_ALIGN: usize = 64;

const TAG_FACT_META: u32 = 1;
const TAG_TOKEN_ARENA: u32 = 2;
const TAG_TOKEN_DICT: u32 = 3;
const TAG_TOKEN_POSTINGS: u32 = 4;
const TAG_WORD_DICT: u32 = 5;
const TAG_WORD_POSTINGS: u32 = 6;
const TAG_ENTITY_DICT: u32 = 7;
const TAG_ENTITY_POSTINGS: u32 = 8;
const TAG_ALIAS_CSR: u32 = 9;
const TAG_RELATION_CSR: u32 = 10;
const TAG_STRING_POOL: u32 = 11;
const TAG_FACET_TABLE: u32 = 12;

/// Bit flags packed into `FactMeta::kind_flags`.
pub const FLAG_KIND_MASK: u16 = 0b11;
pub const FLAG_DERIVED: u16 = 1 << 2;
pub const FLAG_EXPLICIT_VALIDITY: u16 = 1 << 3;
pub const FLAG_SUPERSEDED: u16 = 1 << 4;

const DAY_NONE: i32 = i32::MIN;

/// Fixed 64-byte header at offset 0 of every `.bpack` file.
#[repr(C)]
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub struct BpackHeader {
    pub magic: [u8; 8],
    pub version: u32,
    pub flags: u32,
    pub tokenizer_hash: u64,
    pub num_facts: u32,
    pub num_entities: u32,
    pub num_sections: u32,
    pub reserved: u32,
    pub doc_count: u64,
    pub checksum: u64,
    pub pad: u64,
}

/// Fixed 24-byte section directory entry.
#[repr(C)]
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub struct SectionEntry {
    pub tag: u32,
    pub reserved: u32,
    pub offset: u64,
    pub length: u64,
}

/// Fixed 56-byte per-fact metadata record (8-byte aligned, indexed by `DenseId`).
#[repr(C)]
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub struct FactMeta {
    pub fact_id_hash: u64,
    pub facet_mask: u64,
    pub block_off: u32,
    pub block_len: u16,
    pub kind_flags: u16,
    pub valid_from: i32,
    pub valid_to: i32,
    pub recorded_at: i32,
    pub title_off: u32,
    pub title_len: u16,
    pub source_pack_id: u16,
    pub span_start: u32,
    pub span_end: u32,
    pub pad: u32,
}

impl FactMeta {
    pub fn kind(&self) -> FactKind {
        match self.kind_flags & FLAG_KIND_MASK {
            0 => FactKind::Assertion,
            1 => FactKind::Event,
            2 => FactKind::Preference,
            _ => FactKind::Instruction,
        }
    }

    pub fn is_derived(&self) -> bool {
        (self.kind_flags & FLAG_DERIVED) != 0
    }

    pub fn is_superseded(&self) -> bool {
        (self.kind_flags & FLAG_SUPERSEDED) != 0
    }

    pub fn valid_from_day(&self) -> Option<Day> {
        if self.valid_from == DAY_NONE {
            None
        } else {
            Some(self.valid_from as Day)
        }
    }

    pub fn valid_to_day(&self) -> Option<Day> {
        if self.valid_to == DAY_NONE {
            None
        } else {
            Some(self.valid_to as Day)
        }
    }
}

/// Fixed 32-byte posting dictionary entry, sorted by `key` ascending.
#[repr(C)]
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub struct PostingDictEntry {
    pub key: u64,
    pub offset: u64,
    pub byte_len: u32,
    pub df: u32,
    pub num_blocks: u32,
    pub max_score_bits: u32,
}

impl PostingDictEntry {
    pub fn max_score(&self) -> f32 {
        f32::from_bits(self.max_score_bits)
    }
}

/// Fixed 24-byte relation edge in `RelationCsr`.
#[repr(C)]
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub struct CompactRelationEdge {
    pub src_entity_hash: u64,
    pub dst_entity_hash: u64,
    pub fact_dense_id: u32,
    pub rel_kind: u8,
    pub direction: u8, // 0 = forward (src -> dst), 1 = reverse (dst -> src)
    pub pad: u16,
}

// Compile-time size assertions for binary stability.
const _: () = assert!(std::mem::size_of::<BpackHeader>() == 64);
const _: () = assert!(std::mem::size_of::<SectionEntry>() == 24);
const _: () = assert!(std::mem::size_of::<FactMeta>() == 56);
const _: () = assert!(std::mem::size_of::<PostingDictEntry>() == 32);
const _: () = assert!(std::mem::size_of::<CompactRelationEdge>() == 24);

/// Diagnostics returned by Block-Max WAND search.
#[derive(Clone, Copy, Debug, Default, PartialEq, Eq)]
pub struct SearchStats {
    pub docs_scored: usize,
    pub blocks_skipped: usize,
    pub blocks_decoded: usize,
}

/// One search hit from `Bpack`.
#[derive(Clone, Copy, Debug, PartialEq)]
pub struct BpackHit {
    pub dense_id: u32,
    pub fact_id: FactId,
    pub score: f64,
}

/// Sidecar `.btomb` tombstone bitmap for non-destructive patch removal
/// and supersession without mutating an immutable `.bpack` file.
#[derive(Clone, Debug, PartialEq, Eq)]
pub struct Tombstone {
    pub num_facts: u32,
    bits: Vec<u64>,
}

const BTOMB_MAGIC: [u8; 8] = *b"BTOMB\x00\x01\x00";

impl Tombstone {
    pub fn new(num_facts: u32) -> Self {
        let words = ((num_facts as usize) + 63) / 64;
        Self {
            num_facts,
            bits: vec![0u64; words],
        }
    }

    #[inline]
    pub fn is_dead(&self, dense_id: u32) -> bool {
        let idx = dense_id as usize;
        let word = idx / 64;
        if word >= self.bits.len() {
            return false;
        }
        (self.bits[word] & (1u64 << (idx % 64))) != 0
    }

    #[inline]
    pub fn mark_dead(&mut self, dense_id: u32) {
        let idx = dense_id as usize;
        let word = idx / 64;
        if word < self.bits.len() {
            self.bits[word] |= 1u64 << (idx % 64);
        }
    }

    #[inline]
    pub fn revive(&mut self, dense_id: u32) {
        let idx = dense_id as usize;
        let word = idx / 64;
        if word < self.bits.len() {
            self.bits[word] &= !(1u64 << (idx % 64));
        }
    }

    pub fn dead_count(&self) -> usize {
        self.bits.iter().map(|w| w.count_ones() as usize).sum()
    }

    /// Mark all facts belonging to `facet_mask` bits as dead (reversible
    /// equivalent of `remove_patch` on an immutable `.bpack`).
    pub fn mask_out_facet(&mut self, pack: &Bpack, facet_bit: u64) -> usize {
        let mut count = 0usize;
        for dense_id in 0..pack.num_facts() {
            if let Some(meta) = pack.fact_meta(dense_id) {
                if (meta.facet_mask & facet_bit) != 0 && !self.is_dead(dense_id) {
                    self.mark_dead(dense_id);
                    count += 1;
                }
            }
        }
        count
    }

    pub fn save_to_path(&self, path: &Path) -> io::Result<()> {
        let mut out = Vec::with_capacity(12 + self.bits.len() * 8);
        out.extend_from_slice(&BTOMB_MAGIC);
        out.extend_from_slice(&self.num_facts.to_le_bytes());
        for &w in &self.bits {
            out.extend_from_slice(&w.to_le_bytes());
        }
        std::fs::write(path, out)
    }

    pub fn load_from_path(path: &Path) -> io::Result<Self> {
        let bytes = std::fs::read(path)?;
        if bytes.len() < 12 || bytes[0..8] != BTOMB_MAGIC {
            return Err(io::Error::new(
                io::ErrorKind::InvalidData,
                "invalid .btomb header",
            ));
        }
        let num_facts = u32::from_le_bytes(bytes[8..12].try_into().unwrap());
        let expected_words = (num_facts as usize)
            .checked_add(63)
            .map(|n| n / 64)
            .ok_or_else(|| io::Error::new(io::ErrorKind::InvalidData, "invalid .btomb fact count"))?;
        let expected_len = expected_words
            .checked_mul(8)
            .and_then(|n| n.checked_add(12))
            .ok_or_else(|| io::Error::new(io::ErrorKind::InvalidData, "overflow in .btomb size"))?;
        if bytes.len() != expected_len {
            return Err(io::Error::new(
                io::ErrorKind::InvalidData,
                "truncated .btomb payload",
            ));
        }
        let mut bits = Vec::with_capacity(expected_words);
        for chunk in bytes[12..].chunks_exact(8) {
            bits.push(u64::from_le_bytes(chunk.try_into().unwrap()));
        }
        Ok(Self { num_facts, bits })
    }
}

/// Backing buffer for `Bpack`: read-only POSIX `mmap` on Unix, or owned bytes.
enum Backing {
    #[cfg(unix)]
    Mmap {
        ptr: *mut u8,
        len: usize,
    },
    Owned(Vec<u8>),
}

// Safety: Mmap is read-only (`PROT_READ | MAP_PRIVATE`) and immutable for its lifetime.
#[cfg(unix)]
unsafe impl Send for Backing {}
#[cfg(unix)]
unsafe impl Sync for Backing {}

impl Backing {
    fn as_slice(&self) -> &[u8] {
        match self {
            #[cfg(unix)]
            Backing::Mmap { ptr, len } => {
                if *len == 0 {
                    &[]
                } else {
                    // Safety: ptr was mapped for `len` bytes and stays valid until Drop.
                    unsafe { std::slice::from_raw_parts(*ptr as *const u8, *len) }
                }
            }
            Backing::Owned(v) => v.as_slice(),
        }
    }
}

impl Drop for Backing {
    fn drop(&mut self) {
        #[cfg(unix)]
        if let Backing::Mmap { ptr, len } = self {
            if *len > 0 {
                extern "C" {
                    fn munmap(addr: *mut u8, length: usize) -> i32;
                }
                // Safety: ptr/len came directly from mmap.
                unsafe {
                    let _ = munmap(*ptr, *len);
                }
            }
        }
    }
}

#[cfg(unix)]
fn mmap_readonly(path: &Path) -> io::Result<Backing> {
    use std::os::unix::io::AsRawFd;
    const PROT_READ: i32 = 1;
    const MAP_PRIVATE: i32 = 2;
    extern "C" {
        fn mmap(
            addr: *mut u8,
            length: usize,
            prot: i32,
            flags: i32,
            fd: i32,
            offset: i64,
        ) -> *mut u8;
    }

    let file = File::open(path)?;
    let len = file.metadata()?.len() as usize;
    if len == 0 {
        return Err(io::Error::new(
            io::ErrorKind::InvalidData,
            "empty .bpack file",
        ));
    }
    // Safety: valid fd, PROT_READ | MAP_PRIVATE, offset 0.
    let ptr = unsafe { mmap(std::ptr::null_mut(), len, PROT_READ, MAP_PRIVATE, file.as_raw_fd(), 0) };
    if ptr == (!0usize as *mut u8) {
        return Err(io::Error::last_os_error());
    }
    // Advise random access (MADV_RANDOM = 1 on Linux/macOS) for Block-Max WAND jumps.
    extern "C" {
        fn madvise(addr: *mut u8, length: usize, advice: i32) -> i32;
    }
    unsafe {
        let _ = madvise(ptr, len, 1);
    }
    Ok(Backing::Mmap { ptr, len })
}

#[cfg(not(unix))]
fn mmap_readonly(path: &Path) -> io::Result<Backing> {
    Ok(Backing::Owned(std::fs::read(path)?))
}

/// Options controlling `.bpack` compilation.
#[derive(Clone, Debug, Default)]
pub struct BuildOptions {
    /// Explicit mapping from `fact.source.pack` to facet bit index (0..64).
    /// Any pack not listed here receives an automatic bit index in sorted
    /// pack-name order (modulo 64).
    pub pack_facets: HashMap<String, u8>,
}

/// Immutable, zero-copy `mmap`-backed knowledge pack.
pub struct Bpack {
    backing: Backing,
    header: BpackHeader,
    sections: HashMap<u32, (usize, usize)>,
    facet_names: Vec<(u8, String)>,
}

/// Encode a `u32` using unsigned LEB128 varint.
#[inline]
fn write_varint(mut v: u32, out: &mut Vec<u8>) {
    while v >= 0x80 {
        out.push(((v as u8) & 0x7f) | 0x80);
        v >>= 7;
    }
    out.push(v as u8);
}

/// Decode a `u32` unsigned LEB128 varint, advancing `pos`.
#[inline]
fn read_varint(buf: &[u8], pos: &mut usize) -> Option<u32> {
    let mut result = 0u32;
    let mut shift = 0u32;
    while *pos < buf.len() {
        let byte = buf[*pos];
        *pos += 1;
        result |= ((byte & 0x7f) as u32) << shift;
        if (byte & 0x80) == 0 {
            return Some(result);
        }
        shift += 7;
        if shift >= 35 {
            return None;
        }
    }
    None
}

fn pad_to_align(buf: &mut Vec<u8>, align: usize) {
    let rem = buf.len() % align;
    if rem != 0 {
        buf.resize(buf.len() + (align - rem), 0);
    }
}

fn fact_kind_code(k: FactKind) -> u16 {
    match k {
        FactKind::Assertion => 0,
        FactKind::Event => 1,
        FactKind::Preference => 2,
        FactKind::Instruction => 3,
    }
}

fn rel_kind_code(k: RelationKind) -> u8 {
    match k {
        RelationKind::LocatedIn => 0,
        RelationKind::BornIn => 1,
        RelationKind::DiedIn => 2,
        RelationKind::HeadquarteredIn => 3,
        RelationKind::CitizenOf => 4,
        RelationKind::Capital => 5,
        RelationKind::CreatedBy => 6,
        RelationKind::CountryOfOrigin => 7,
        RelationKind::SubclassOf => 8,
        RelationKind::PartOf => 9,
        RelationKind::DependsOn => 10,
        RelationKind::Requires => 11,
        RelationKind::Before => 12,
        RelationKind::Comparative => 13,
        RelationKind::Unavailable => 14,
        RelationKind::UniversalIsA => 15,
        RelationKind::NoIsA => 16,
    }
}

fn encode_day(d: Option<Day>) -> i32 {
    match d {
        None => DAY_NONE,
        Some(v) => v.clamp((DAY_NONE + 1) as i64, i32::MAX as i64) as i32,
    }
}

fn read_u16_le(b: &[u8], off: usize) -> u16 {
    u16::from_le_bytes(b[off..off + 2].try_into().unwrap())
}

fn read_u32_le(b: &[u8], off: usize) -> u32 {
    u32::from_le_bytes(b[off..off + 4].try_into().unwrap())
}

fn read_i32_le(b: &[u8], off: usize) -> i32 {
    i32::from_le_bytes(b[off..off + 4].try_into().unwrap())
}

fn read_u64_le(b: &[u8], off: usize) -> u64 {
    u64::from_le_bytes(b[off..off + 8].try_into().unwrap())
}

fn write_header(h: &BpackHeader, out: &mut [u8]) {
    out[0..8].copy_from_slice(&h.magic);
    out[8..12].copy_from_slice(&h.version.to_le_bytes());
    out[12..16].copy_from_slice(&h.flags.to_le_bytes());
    out[16..24].copy_from_slice(&h.tokenizer_hash.to_le_bytes());
    out[24..28].copy_from_slice(&h.num_facts.to_le_bytes());
    out[28..32].copy_from_slice(&h.num_entities.to_le_bytes());
    out[32..36].copy_from_slice(&h.num_sections.to_le_bytes());
    out[36..40].copy_from_slice(&h.reserved.to_le_bytes());
    out[40..48].copy_from_slice(&h.doc_count.to_le_bytes());
    out[48..56].copy_from_slice(&h.checksum.to_le_bytes());
    out[56..64].copy_from_slice(&h.pad.to_le_bytes());
}

fn parse_header(b: &[u8]) -> io::Result<BpackHeader> {
    if b.len() < 64 {
        return Err(io::Error::new(
            io::ErrorKind::InvalidData,
            "file smaller than 64B header",
        ));
    }
    let mut magic = [0u8; 8];
    magic.copy_from_slice(&b[0..8]);
    if magic != BPACK_MAGIC {
        return Err(io::Error::new(
            io::ErrorKind::InvalidData,
            "invalid .bpack magic",
        ));
    }
    let version = read_u32_le(b, 8);
    if version != BPACK_VERSION {
        return Err(io::Error::new(
            io::ErrorKind::InvalidData,
            format!("unsupported .bpack version {version}"),
        ));
    }
    Ok(BpackHeader {
        magic,
        version,
        flags: read_u32_le(b, 12),
        tokenizer_hash: read_u64_le(b, 16),
        num_facts: read_u32_le(b, 24),
        num_entities: read_u32_le(b, 28),
        num_sections: read_u32_le(b, 32),
        reserved: read_u32_le(b, 36),
        doc_count: read_u64_le(b, 40),
        checksum: read_u64_le(b, 48),
        pad: read_u64_le(b, 56),
    })
}

fn compute_checksum(buf: &[u8]) -> u64 {
    // FNV-1a over header[0..48] + body[64..], skipping the checksum/pad fields.
    let mut hash: u64 = 0xcbf2_9ce4_8422_2325;
    for &byte in &buf[0..48] {
        hash ^= byte as u64;
        hash = hash.wrapping_mul(0x0000_0100_0000_01b3);
    }
    for &byte in &buf[64..] {
        hash ^= byte as u64;
        hash = hash.wrapping_mul(0x0000_0100_0000_01b3);
    }
    hash
}

fn encode_fact_meta(m: &FactMeta, out: &mut Vec<u8>) {
    out.extend_from_slice(&m.fact_id_hash.to_le_bytes());
    out.extend_from_slice(&m.facet_mask.to_le_bytes());
    out.extend_from_slice(&m.block_off.to_le_bytes());
    out.extend_from_slice(&m.block_len.to_le_bytes());
    out.extend_from_slice(&m.kind_flags.to_le_bytes());
    out.extend_from_slice(&m.valid_from.to_le_bytes());
    out.extend_from_slice(&m.valid_to.to_le_bytes());
    out.extend_from_slice(&m.recorded_at.to_le_bytes());
    out.extend_from_slice(&m.title_off.to_le_bytes());
    out.extend_from_slice(&m.title_len.to_le_bytes());
    out.extend_from_slice(&m.source_pack_id.to_le_bytes());
    out.extend_from_slice(&m.span_start.to_le_bytes());
    out.extend_from_slice(&m.span_end.to_le_bytes());
    out.extend_from_slice(&m.pad.to_le_bytes());
}

fn decode_fact_meta(b: &[u8]) -> FactMeta {
    FactMeta {
        fact_id_hash: read_u64_le(b, 0),
        facet_mask: read_u64_le(b, 8),
        block_off: read_u32_le(b, 16),
        block_len: read_u16_le(b, 20),
        kind_flags: read_u16_le(b, 22),
        valid_from: read_i32_le(b, 24),
        valid_to: read_i32_le(b, 28),
        recorded_at: read_i32_le(b, 32),
        title_off: read_u32_le(b, 36),
        title_len: read_u16_le(b, 40),
        source_pack_id: read_u16_le(b, 42),
        span_start: read_u32_le(b, 44),
        span_end: read_u32_le(b, 48),
        pad: read_u32_le(b, 52),
    }
}

fn encode_dict_entry(e: &PostingDictEntry, out: &mut Vec<u8>) {
    out.extend_from_slice(&e.key.to_le_bytes());
    out.extend_from_slice(&e.offset.to_le_bytes());
    out.extend_from_slice(&e.byte_len.to_le_bytes());
    out.extend_from_slice(&e.df.to_le_bytes());
    out.extend_from_slice(&e.num_blocks.to_le_bytes());
    out.extend_from_slice(&e.max_score_bits.to_le_bytes());
}

fn decode_dict_entry(b: &[u8]) -> PostingDictEntry {
    PostingDictEntry {
        key: read_u64_le(b, 0),
        offset: read_u64_le(b, 8),
        byte_len: read_u32_le(b, 16),
        df: read_u32_le(b, 20),
        num_blocks: read_u32_le(b, 24),
        max_score_bits: read_u32_le(b, 28),
    }
}

/// Build Block-Max encoded postings and sorted dictionary from `(key -> sorted unique dense_ids)`.
fn build_block_max_channel(
    postings_map: &HashMap<u64, Vec<u32>>,
    doc_count: u64,
    fact_kind_weights: &[f32],
) -> (Vec<u8>, Vec<u8>) {
    let mut keys: Vec<u64> = postings_map.keys().copied().collect();
    keys.sort_unstable();

    let mut dict_bytes = Vec::with_capacity(keys.len() * 32);
    let mut post_bytes = Vec::new();
    let n = doc_count.max(1) as f64;

    for key in keys {
        let docs = &postings_map[&key];
        if docs.is_empty() {
            continue;
        }
        let df = docs.len() as u32;
        let surprisal = (n / df as f64).log2() as f32;
        let start_off = post_bytes.len() as u64;
        let mut global_max: f32 = 0.0;
        let mut num_blocks: u32 = 0;

        for chunk in docs.chunks(BLOCK_SIZE) {
            num_blocks += 1;
            let last_doc = *chunk.last().unwrap();
            let mut block_max: f32 = 0.0;
            for &d in chunk {
                let s = surprisal * fact_kind_weights[d as usize];
                if s > block_max {
                    block_max = s;
                }
            }
            if block_max > global_max {
                global_max = block_max;
            }

            // Encode deltas inside block.
            let mut delta_buf = Vec::with_capacity(chunk.len() * 2);
            let mut prev = 0u32;
            for (i, &d) in chunk.iter().enumerate() {
                let delta = if i == 0 { d } else { d - prev };
                write_varint(delta, &mut delta_buf);
                prev = d;
            }

            // Block header (12B): last_doc_id(u32), block_max(f32), count(u16), payload_len(u16)
            post_bytes.extend_from_slice(&last_doc.to_le_bytes());
            post_bytes.extend_from_slice(&block_max.to_bits().to_le_bytes());
            post_bytes.extend_from_slice(&(chunk.len() as u16).to_le_bytes());
            post_bytes.extend_from_slice(&(delta_buf.len() as u16).to_le_bytes());
            post_bytes.extend_from_slice(&delta_buf);
        }

        let byte_len = (post_bytes.len() as u64 - start_off) as u32;
        let entry = PostingDictEntry {
            key,
            offset: start_off,
            byte_len,
            df,
            num_blocks,
            max_score_bits: global_max.to_bits(),
        };
        encode_dict_entry(&entry, &mut dict_bytes);
    }

    (dict_bytes, post_bytes)
}

/// Compile an in-memory `Store` + `Index` into `.bpack` v1 bytes.
pub fn compile_to_bytes<T: Tokenizer>(
    store: &Store,
    index: &Index,
    tokenizer: &T,
    opts: &BuildOptions,
) -> Vec<u8> {
    // 1. Canonical deterministic ordering of facts by FactId ascending.
    let mut facts: Vec<&Fact> = store.all_facts().collect();
    facts.sort_unstable_by_key(|f| f.id);

    let num_facts = facts.len() as u32;
    let mut fact_id_to_dense: HashMap<FactId, u32> = HashMap::with_capacity(facts.len());
    for (idx, f) in facts.iter().enumerate() {
        fact_id_to_dense.insert(f.id, idx as u32);
    }

    // 2. Assign source pack IDs and facet bits (0..64).
    let mut pack_names: Vec<String> = facts.iter().map(|f| f.source.pack.clone()).collect();
    pack_names.sort();
    pack_names.dedup();
    let mut pack_to_id: HashMap<String, u16> = HashMap::new();
    let mut pack_to_facet_bit: HashMap<String, u8> = HashMap::new();
    let mut facet_table_entries: Vec<(u8, String)> = Vec::new();
    for (idx, name) in pack_names.iter().enumerate() {
        pack_to_id.insert(name.clone(), idx as u16);
        let bit = opts
            .pack_facets
            .get(name)
            .copied()
            .unwrap_or((idx % 64) as u8);
        pack_to_facet_bit.insert(name.clone(), bit);
        facet_table_entries.push((bit, name.clone()));
    }

    // 3. Build StringPool, TokenArena, FactMeta[], and per-fact weights.
    let mut string_pool: Vec<u8> = Vec::new();
    let mut token_arena: Vec<u8> = Vec::new();
    let mut fact_metas: Vec<u8> = Vec::with_capacity(facts.len() * 56);
    let mut fact_kind_weights: Vec<f32> = Vec::with_capacity(facts.len());
    let mut token_word_offset: u32 = 0;

    for f in &facts {
        let kw = kind_weight(f.kind) as f32;
        fact_kind_weights.push(kw);

        let block_off = token_word_offset;
        let block_len = f.block.tokens.len().min(u16::MAX as usize) as u16;
        for &tok in &f.block.tokens[..block_len as usize] {
            token_arena.extend_from_slice(&tok.to_le_bytes());
        }
        token_word_offset = token_word_offset.saturating_add(block_len as u32);

        let (title_off, title_len) = if let Some(ref t) = f.source.title {
            let off = string_pool.len() as u32;
            let bytes = t.as_bytes();
            let len = bytes.len().min(u16::MAX as usize);
            string_pool.extend_from_slice(&bytes[..len]);
            (off, len as u16)
        } else {
            (0, 0)
        };

        let mut flags = fact_kind_code(f.kind);
        if !f.derived_from.is_empty() {
            flags |= FLAG_DERIVED;
        }
        if f.validity_explicit {
            flags |= FLAG_EXPLICIT_VALIDITY;
        }
        if f.superseded_by.is_some() {
            flags |= FLAG_SUPERSEDED;
        }

        let facet_bit = *pack_to_facet_bit.get(&f.source.pack).unwrap_or(&0);
        let facet_mask = 1u64 << (facet_bit & 63);
        let source_pack_id = *pack_to_id.get(&f.source.pack).unwrap_or(&0);

        let meta = FactMeta {
            fact_id_hash: f.id,
            facet_mask,
            block_off,
            block_len,
            kind_flags: flags,
            valid_from: encode_day(f.valid_from),
            valid_to: encode_day(f.valid_to),
            recorded_at: encode_day(Some(f.recorded_at)),
            title_off,
            title_len,
            source_pack_id,
            span_start: f.source.span.0.min(u32::MAX as usize) as u32,
            span_end: f.source.span.1.min(u32::MAX as usize) as u32,
            pad: 0,
        };
        encode_fact_meta(&meta, &mut fact_metas);
    }

    // 4. Build Block-Max postings for Token, Word, and Entity channels.
    let mut tok_postings: HashMap<u64, Vec<u32>> = HashMap::new();
    for (&tok, ids) in &index.postings {
        let mut dense: Vec<u32> = ids
            .iter()
            .filter_map(|id| fact_id_to_dense.get(id).copied())
            .collect();
        dense.sort_unstable();
        dense.dedup();
        if !dense.is_empty() {
            tok_postings.insert(tok as u64, dense);
        }
    }
    let (tok_dict, tok_post) =
        build_block_max_channel(&tok_postings, index.doc_count, &fact_kind_weights);

    let mut word_postings: HashMap<u64, Vec<u32>> = HashMap::new();
    for (&wh, ids) in &index.word_postings {
        let mut dense: Vec<u32> = ids
            .iter()
            .filter_map(|id| fact_id_to_dense.get(id).copied())
            .collect();
        dense.sort_unstable();
        dense.dedup();
        if !dense.is_empty() {
            word_postings.insert(wh, dense);
        }
    }
    let (word_dict, word_post) =
        build_block_max_channel(&word_postings, index.doc_count, &fact_kind_weights);

    let mut ent_postings: HashMap<u64, Vec<u32>> = HashMap::new();
    for (surf, ids) in &index.entity_postings {
        let key = fnv1a(surf.to_lowercase().as_bytes());
        let entry = ent_postings.entry(key).or_default();
        for id in ids {
            if let Some(&d) = fact_id_to_dense.get(id) {
                entry.push(d);
            }
        }
    }
    for v in ent_postings.values_mut() {
        v.sort_unstable();
        v.dedup();
    }
    let num_entities = ent_postings.len() as u32;
    let (ent_dict, ent_post) =
        build_block_max_channel(&ent_postings, index.doc_count, &fact_kind_weights);

    // 5. Build Alias & Predicate CSR:
    // [offsets: u32 * (num_facts + 1)] [payload: sequence of (kind: u8, len: u16, tokens: [u32])]
    let mut alias_offsets: Vec<u32> = Vec::with_capacity(facts.len() + 1);
    let mut alias_payload: Vec<u8> = Vec::new();
    for f in &facts {
        alias_offsets.push(alias_payload.len() as u32);
        for ent in &f.entities {
            for seq in &ent.alias_token_seqs {
                if seq.is_empty() || seq.len() > u16::MAX as usize {
                    continue;
                }
                alias_payload.push(0u8); // 0 = entity alias seq
                alias_payload.extend_from_slice(&(seq.len() as u16).to_le_bytes());
                for &t in seq {
                    alias_payload.extend_from_slice(&t.to_le_bytes());
                }
            }
        }
        for seq in &f.predicate_token_seqs {
            if seq.is_empty() || seq.len() > u16::MAX as usize {
                continue;
            }
            alias_payload.push(1u8); // 1 = predicate seq
            alias_payload.extend_from_slice(&(seq.len() as u16).to_le_bytes());
            for &t in seq {
                alias_payload.extend_from_slice(&t.to_le_bytes());
            }
        }
    }
    alias_offsets.push(alias_payload.len() as u32);
    let mut alias_csr = Vec::with_capacity(alias_offsets.len() * 4 + alias_payload.len());
    for off in alias_offsets {
        alias_csr.extend_from_slice(&off.to_le_bytes());
    }
    alias_csr.extend_from_slice(&alias_payload);

    // 6. Build RelationGraph CSR (sorted by src_entity_hash ascending for O(log E) range lookup).
    let mut rel_edges: Vec<CompactRelationEdge> = Vec::new();
    for (idx, f) in facts.iter().enumerate() {
        if let Some(ref rel) = f.relation {
            let src_h = fnv1a(rel.subject.to_lowercase().as_bytes());
            let dst_h = fnv1a(rel.object.to_lowercase().as_bytes());
            let rk = rel_kind_code(rel.kind);
            rel_edges.push(CompactRelationEdge {
                src_entity_hash: src_h,
                dst_entity_hash: dst_h,
                fact_dense_id: idx as u32,
                rel_kind: rk,
                direction: 0,
                pad: 0,
            });
            rel_edges.push(CompactRelationEdge {
                src_entity_hash: dst_h,
                dst_entity_hash: src_h,
                fact_dense_id: idx as u32,
                rel_kind: rk,
                direction: 1,
                pad: 0,
            });
        }
    }
    rel_edges.sort_unstable_by_key(|e| (e.src_entity_hash, e.direction, e.fact_dense_id));
    let mut rel_csr = Vec::with_capacity(rel_edges.len() * 24);
    for e in &rel_edges {
        rel_csr.extend_from_slice(&e.src_entity_hash.to_le_bytes());
        rel_csr.extend_from_slice(&e.dst_entity_hash.to_le_bytes());
        rel_csr.extend_from_slice(&e.fact_dense_id.to_le_bytes());
        rel_csr.push(e.rel_kind);
        rel_csr.push(e.direction);
        rel_csr.extend_from_slice(&e.pad.to_le_bytes());
    }

    // 7. Build Facet table section: [count: u32] repeated [(bit: u8, name_len: u16, name_utf8)]
    let mut facet_table = Vec::new();
    facet_table.extend_from_slice(&(facet_table_entries.len() as u32).to_le_bytes());
    for (bit, name) in &facet_table_entries {
        let nb = name.as_bytes();
        let nlen = nb.len().min(u16::MAX as usize);
        facet_table.push(*bit);
        facet_table.extend_from_slice(&(nlen as u16).to_le_bytes());
        facet_table.extend_from_slice(&nb[..nlen]);
    }

    // 8. Assemble file with 64-byte section alignment.
    let sections_data: Vec<(u32, Vec<u8>)> = vec![
        (TAG_FACT_META, fact_metas),
        (TAG_TOKEN_ARENA, token_arena),
        (TAG_TOKEN_DICT, tok_dict),
        (TAG_TOKEN_POSTINGS, tok_post),
        (TAG_WORD_DICT, word_dict),
        (TAG_WORD_POSTINGS, word_post),
        (TAG_ENTITY_DICT, ent_dict),
        (TAG_ENTITY_POSTINGS, ent_post),
        (TAG_ALIAS_CSR, alias_csr),
        (TAG_RELATION_CSR, rel_csr),
        (TAG_STRING_POOL, string_pool),
        (TAG_FACET_TABLE, facet_table),
    ];

    let num_sections = sections_data.len() as u32;
    let dir_bytes_len = sections_data.len() * 24;
    let mut out = vec![0u8; 64 + dir_bytes_len];
    pad_to_align(&mut out, SECTION_ALIGN);

    let mut dir_entries: Vec<SectionEntry> = Vec::with_capacity(sections_data.len());
    for (tag, data) in sections_data {
        pad_to_align(&mut out, SECTION_ALIGN);
        let offset = out.len() as u64;
        let length = data.len() as u64;
        out.extend_from_slice(&data);
        dir_entries.push(SectionEntry {
            tag,
            reserved: 0,
            offset,
            length,
        });
    }

    // Write section directory immediately after 64B header.
    for (i, entry) in dir_entries.iter().enumerate() {
        let base = 64 + i * 24;
        out[base..base + 4].copy_from_slice(&entry.tag.to_le_bytes());
        out[base + 4..base + 8].copy_from_slice(&entry.reserved.to_le_bytes());
        out[base + 8..base + 16].copy_from_slice(&entry.offset.to_le_bytes());
        out[base + 16..base + 24].copy_from_slice(&entry.length.to_le_bytes());
    }

    let mut header = BpackHeader {
        magic: BPACK_MAGIC,
        version: BPACK_VERSION,
        flags: 0,
        tokenizer_hash: fnv1a(tokenizer.id().as_bytes()),
        num_facts,
        num_entities,
        num_sections,
        reserved: 0,
        doc_count: index.doc_count,
        checksum: 0,
        pad: 0,
    };
    write_header(&header, &mut out[0..64]);
    header.checksum = compute_checksum(&out);
    write_header(&header, &mut out[0..64]);
    out
}

/// Write a compiled `.bpack` directly to disk.
pub fn write_bpack<T: Tokenizer>(
    path: &Path,
    store: &Store,
    index: &Index,
    tokenizer: &T,
    opts: &BuildOptions,
) -> io::Result<usize> {
    let bytes = compile_to_bytes(store, index, tokenizer, opts);
    let mut f = File::create(path)?;
    f.write_all(&bytes)?;
    Ok(bytes.len())
}

impl Bpack {
    /// Open a `.bpack` file via read-only `mmap`, validating magic, version,
    /// section bounds, and FNV-1a checksum.
    pub fn open(path: &Path) -> io::Result<Self> {
        let backing = mmap_readonly(path)?;
        Self::from_backing(backing)
    }

    /// Construct a `Bpack` directly from owned bytes (useful for tests).
    pub fn from_bytes(bytes: Vec<u8>) -> io::Result<Self> {
        Self::from_backing(Backing::Owned(bytes))
    }

    fn from_backing(backing: Backing) -> io::Result<Self> {
        let buf = backing.as_slice();
        let header = parse_header(buf)?;
        let expected_checksum = compute_checksum(buf);
        if header.checksum != expected_checksum {
            return Err(io::Error::new(
                io::ErrorKind::InvalidData,
                "corrupted .bpack checksum",
            ));
        }

        let dir_end = (header.num_sections as usize)
            .checked_mul(24)
            .and_then(|n| n.checked_add(64))
            .ok_or_else(|| io::Error::new(io::ErrorKind::InvalidData, "section directory overflow"))?;
        if dir_end > buf.len() {
            return Err(io::Error::new(
                io::ErrorKind::InvalidData,
                "truncated section directory",
            ));
        }
        let mut sections = HashMap::with_capacity(header.num_sections as usize);
        for i in 0..(header.num_sections as usize) {
            let base = 64 + i * 24;
            let tag = read_u32_le(buf, base);
            let off = read_u64_le(buf, base + 8) as usize;
            let len = read_u64_le(buf, base + 16) as usize;
            if off.checked_add(len).map_or(true, |end| end > buf.len()) {
                return Err(io::Error::new(
                    io::ErrorKind::InvalidData,
                    format!("section {tag} out of bounds"),
                ));
            }
            sections.insert(tag, (off, len));
        }

        // Parse facet table for human-readable inspection and facet_mask lookup.
        let mut facet_names = Vec::new();
        if let Some(&(off, len)) = sections.get(&TAG_FACET_TABLE) {
            if len >= 4 {
                let sec = &buf[off..off + len];
                let count = read_u32_le(sec, 0) as usize;
                let mut pos = 4usize;
                for _ in 0..count {
                    if pos + 3 > sec.len() {
                        break;
                    }
                    let bit = sec[pos];
                    let nlen = read_u16_le(sec, pos + 1) as usize;
                    pos += 3;
                    if pos + nlen > sec.len() {
                        break;
                    }
                    if let Ok(s) = std::str::from_utf8(&sec[pos..pos + nlen]) {
                        facet_names.push((bit, s.to_string()));
                    }
                    pos += nlen;
                }
            }
        }

        Ok(Self {
            backing,
            header,
            sections,
            facet_names,
        })
    }

    pub fn header(&self) -> &BpackHeader {
        &self.header
    }

    pub fn num_facts(&self) -> u32 {
        self.header.num_facts
    }

    pub fn doc_count(&self) -> u64 {
        self.header.doc_count
    }

    pub fn verify_tokenizer<T: Tokenizer>(&self, tokenizer: &T) -> bool {
        fnv1a(tokenizer.id().as_bytes()) == self.header.tokenizer_hash
    }

    pub fn facet_names(&self) -> &[(u8, String)] {
        &self.facet_names
    }

    /// Resolve a pack name to its single-bit `facet_mask`.
    pub fn facet_mask_for_pack(&self, pack_name: &str) -> Option<u64> {
        self.facet_names
            .iter()
            .find(|(_, name)| name == pack_name)
            .map(|(bit, _)| 1u64 << (*bit & 63))
    }

    fn section_slice(&self, tag: u32) -> &[u8] {
        match self.sections.get(&tag) {
            Some(&(off, len)) => &self.backing.as_slice()[off..off + len],
            None => &[],
        }
    }

    /// O(1) lookup of a fact's fixed metadata by dense id.
    pub fn fact_meta(&self, dense_id: u32) -> Option<FactMeta> {
        if dense_id >= self.header.num_facts {
            return None;
        }
        let sec = self.section_slice(TAG_FACT_META);
        let off = (dense_id as usize) * 56;
        if off + 56 > sec.len() {
            return None;
        }
        Some(decode_fact_meta(&sec[off..off + 56]))
    }

    /// Zero-allocation read of a fact's `TokenBlock` into a reusable buffer (B4).
    pub fn fact_tokens_into(&self, dense_id: u32, out: &mut Vec<TokenId>) {
        out.clear();
        let Some(meta) = self.fact_meta(dense_id) else {
            return;
        };
        let arena = self.section_slice(TAG_TOKEN_ARENA);
        let count = meta.block_len as usize;
        let Some(start) = (meta.block_off as usize).checked_mul(4) else {
            return;
        };
        let Some(end) = count.checked_mul(4).and_then(|n| start.checked_add(n)) else {
            return;
        };
        if end > arena.len() {
            return;
        }
        out.reserve(count);
        for chunk in arena[start..end].chunks_exact(4) {
            out.push(u32::from_le_bytes(chunk.try_into().unwrap()));
        }
    }

    /// Return the verbatim byte span `(start, end)` stored in `FactMeta` (E4).
    pub fn fact_span(&self, dense_id: u32) -> Option<(usize, usize)> {
        let meta = self.fact_meta(dense_id)?;
        let s = meta.span_start as usize;
        let e = meta.span_end as usize;
        if e > s { Some((s, e)) } else { None }
    }

    /// Extract the exact verbatim slice from `source_text` using `FactMeta`'s byte span (E4).
    pub fn verbatim_excerpt<'a>(&self, dense_id: u32, source_text: &'a str) -> Option<&'a str> {
        let (s, e) = self.fact_span(dense_id)?;
        if e <= source_text.len() && source_text.is_char_boundary(s) && source_text.is_char_boundary(e) {
            Some(&source_text[s..e])
        } else {
            None
        }
    }

    /// Read a fact's `TokenBlock` directly from `TokenArena`.
    pub fn fact_tokens(&self, dense_id: u32) -> Vec<TokenId> {
        let mut out = Vec::new();
        self.fact_tokens_into(dense_id, &mut out);
        out
    }

    /// Read a fact's optional source title from `StringPool`.
    pub fn fact_title(&self, dense_id: u32) -> Option<&str> {
        let meta = self.fact_meta(dense_id)?;
        if meta.title_len == 0 {
            return None;
        }
        let pool = self.section_slice(TAG_STRING_POOL);
        let start = meta.title_off as usize;
        let end = start.checked_add(meta.title_len as usize)?;
        if end > pool.len() {
            return None;
        }
        std::str::from_utf8(&pool[start..end]).ok()
    }

    /// Resolve a fact's exact `source.pack` name via `FactMeta::source_pack_id` (preserving
    /// distinct pack names even when >64 packs share the 64-bit `facet_mask` modulo 64).
    pub fn fact_pack_name(&self, dense_id: u32) -> Option<&str> {
        let meta = self.fact_meta(dense_id)?;
        if let Some((_, name)) = self.facet_names.get(meta.source_pack_id as usize) {
            return Some(name.as_str());
        }
        if meta.facet_mask != 0 {
            let bit = meta.facet_mask.trailing_zeros() as u8;
            if let Some((_, name)) = self.facet_names.iter().find(|(b, _)| *b == bit) {
                return Some(name.as_str());
            }
        }
        None
    }

    /// Decode `FactMeta::recorded_at` back to an optional [`Day`].
    pub fn fact_recorded_day(&self, dense_id: u32) -> Option<Day> {
        let meta = self.fact_meta(dense_id)?;
        if meta.recorded_at == DAY_NONE {
            None
        } else {
            Some(meta.recorded_at as Day)
        }
    }

    /// Returns `true` if `dense_id` was derived transitively at write time (`FLAG_DERIVED`).
    pub fn is_fact_derived(&self, dense_id: u32) -> bool {
        self.fact_meta(dense_id)
            .map(|m| (m.kind_flags & FLAG_DERIVED) != 0)
            .unwrap_or(false)
    }

    /// Read all `(kind, token_ids)` sequences from `TAG_ALIAS_CSR` for `dense_id`
    /// (`kind == 0`: entity alias sequence; `kind == 1`: predicate sequence).
    pub fn fact_alias_token_seqs(&self, dense_id: u32) -> Vec<(u8, Vec<TokenId>)> {
        let mut out = Vec::new();
        if dense_id >= self.header.num_facts {
            return out;
        }
        let sec = self.section_slice(TAG_ALIAS_CSR);
        let n_offsets = (self.header.num_facts as usize).saturating_add(1);
        let Some(header_bytes) = n_offsets.checked_mul(4) else {
            return out;
        };
        if sec.len() < header_bytes {
            return out;
        }
        let idx = dense_id as usize;
        let off_start = read_u32_le(sec, idx * 4) as usize;
        let off_end = read_u32_le(sec, (idx + 1) * 4) as usize;
        let Some(abs_start) = header_bytes.checked_add(off_start) else {
            return out;
        };
        let Some(abs_end) = header_bytes.checked_add(off_end) else {
            return out;
        };
        if abs_start > abs_end || abs_end > sec.len() {
            return out;
        }
        let mut pos = abs_start;
        while pos.checked_add(3).map_or(false, |e| e <= abs_end) {
            let kind = sec[pos];
            let seq_len = read_u16_le(sec, pos + 1) as usize;
            pos += 3;
            let Some(byte_len) = seq_len.checked_mul(4) else {
                break;
            };
            let Some(seq_end) = pos.checked_add(byte_len) else {
                break;
            };
            if seq_end > abs_end {
                break;
            }
            let mut toks = Vec::with_capacity(seq_len);
            for chunk in sec[pos..seq_end].chunks_exact(4) {
                toks.push(u32::from_le_bytes(chunk.try_into().unwrap()));
            }
            out.push((kind, toks));
            pos = seq_end;
        }
        out
    }

    /// Binary search a sorted posting dictionary section.
    fn lookup_dict(&self, dict_tag: u32, key: u64) -> Option<PostingDictEntry> {
        let dict = self.section_slice(dict_tag);
        let n = dict.len() / 32;
        if n == 0 {
            return None;
        }
        let mut lo = 0usize;
        let mut hi = n;
        while lo < hi {
            let mid = lo + (hi - lo) / 2;
            let k = read_u64_le(dict, mid * 32);
            if k < key {
                lo = mid + 1;
            } else if k > key {
                hi = mid;
            } else {
                return Some(decode_dict_entry(&dict[mid * 32..mid * 32 + 32]));
            }
        }
        None
    }

    /// Surprisal `-log2(df / N)` for a token directly from `TokenDict`.
    pub fn token_surprisal(&self, token: TokenId) -> f64 {
        if self.header.doc_count == 0 {
            return 0.0;
        }
        match self.lookup_dict(TAG_TOKEN_DICT, token as u64) {
            Some(entry) if entry.df > 0 => {
                (self.header.doc_count as f64 / entry.df as f64).log2()
            }
            _ => (self.header.doc_count as f64 + 1.0).log2(),
        }
    }

    /// Look up all compact relation edges incident on `entity_surface`
    /// (direction 0 = outgoing, 1 = incoming).
    pub fn relation_edges(&self, entity_surface: &str) -> Vec<CompactRelationEdge> {
        let sec = self.section_slice(TAG_RELATION_CSR);
        let n = sec.len() / 24;
        if n == 0 {
            return Vec::new();
        }
        let key = fnv1a(entity_surface.to_lowercase().as_bytes());
        // Lower bound binary search on src_entity_hash.
        let mut lo = 0usize;
        let mut hi = n;
        while lo < hi {
            let mid = lo + (hi - lo) / 2;
            let k = read_u64_le(sec, mid * 24);
            if k < key {
                lo = mid + 1;
            } else {
                hi = mid;
            }
        }
        let mut out = Vec::new();
        let mut idx = lo;
        while idx < n {
            let off = idx * 24;
            let k = read_u64_le(sec, off);
            if k != key {
                break;
            }
            out.push(CompactRelationEdge {
                src_entity_hash: k,
                dst_entity_hash: read_u64_le(sec, off + 8),
                fact_dense_id: read_u32_le(sec, off + 16),
                rel_kind: sec[off + 20],
                direction: sec[off + 21],
                pad: 0,
            });
            idx += 1;
        }
        out
    }

    /// Exact Top-K retrieval using **Block-Max WAND** over 128-doc blocks,
    /// with optional `facet_filter` (bitmask; `None` = all facets) and
    /// optional `.btomb` tombstone bitmap.
    ///
    /// Returns `(hits sorted by (score desc, fact_id asc), SearchStats)`.
    pub fn search_block_max_wand(
        &self,
        query_tokens: &[TokenId],
        facet_filter: Option<u64>,
        tombstone: Option<&Tombstone>,
        top_k: usize,
    ) -> (Vec<BpackHit>, SearchStats) {
        let mut stats = SearchStats::default();
        if top_k == 0 || query_tokens.is_empty() || self.header.num_facts == 0 {
            return (Vec::new(), stats);
        }

        // Deduplicate query tokens.
        let mut uniq: Vec<TokenId> = query_tokens.to_vec();
        uniq.sort_unstable();
        uniq.dedup();

        let post_sec = self.section_slice(TAG_TOKEN_POSTINGS);
        let mut cursors: Vec<BlockCursor<'_>> = Vec::new();
        for tok in uniq {
            if let Some(entry) = self.lookup_dict(TAG_TOKEN_DICT, tok as u64) {
                let start = entry.offset as usize;
                let end = start + entry.byte_len as usize;
                if end <= post_sec.len() && entry.num_blocks > 0 {
                    let surprisal =
                        (self.header.doc_count.max(1) as f64 / entry.df.max(1) as f64).log2();
                    let c = BlockCursor::new(
                        &post_sec[start..end],
                        entry.num_blocks as usize,
                        entry.max_score(),
                        surprisal,
                    );
                    if c.has_doc() {
                        cursors.push(c);
                    }
                }
            }
        }
        if cursors.is_empty() {
            return (Vec::new(), stats);
        }

        // Min-heap of size <= top_k storing worst hit on top.
        let mut heap: BinaryHeap<HeapHit> = BinaryHeap::with_capacity(top_k + 1);
        let mut theta: f64 = 0.0;

        loop {
            // Remove exhausted cursors.
            cursors.retain(|c| c.has_doc());
            if cursors.is_empty() {
                break;
            }
            // Sort by current doc_id ascending.
            cursors.sort_unstable_by_key(|c| c.cur_doc());

            // 1. Find pivot term where cumulative global upper bound > theta.
            let mut ub_sum = 0.0f64;
            let mut pivot_idx = None;
            for (i, c) in cursors.iter().enumerate() {
                ub_sum += c.global_max as f64;
                if ub_sum > theta || heap.len() < top_k {
                    pivot_idx = Some(i);
                    break;
                }
            }
            let Some(p_idx) = pivot_idx else {
                break;
            };
            let pivot_doc = cursors[p_idx].cur_doc();

            // Extend pivot_idx to include all cursors currently at pivot_doc.
            let mut p_end = p_idx;
            while p_end + 1 < cursors.len() && cursors[p_end + 1].cur_doc() == pivot_doc {
                p_end += 1;
            }

            // 2. Block-Max check: sum block_max_score for all cursors up to p_end
            //    aligned to blocks covering pivot_doc.
            let mut bm_sum = 0.0f64;
            let mut min_block_end = u32::MAX;
            for c in &mut cursors[..=p_end] {
                if let Some((b_max, b_end)) = c.shallow_block_for(pivot_doc, &mut stats) {
                    bm_sum += b_max as f64;
                    if b_end < min_block_end {
                        min_block_end = b_end;
                    }
                }
            }

            if heap.len() >= top_k && bm_sum + 1e-6 < theta {
                // Exact Ding & Suel Block-Max skip: clamp jump target to the next
                // cursor beyond p_end so no higher-term doc in (pivot_doc..=min_block_end]
                // can be skipped, and advance only the highest-UB cursor in 0..=p_end
                // (or pivot_doc + 1 if clamped).
                let next_after_pivot = if p_end + 1 < cursors.len() {
                    cursors[p_end + 1].cur_doc()
                } else {
                    u32::MAX
                };
                let next_target = min_block_end
                    .saturating_add(1)
                    .min(next_after_pivot)
                    .max(pivot_doc.saturating_add(1));
                let mut best_c = 0usize;
                for i in 1..=p_end {
                    if cursors[i].global_max > cursors[best_c].global_max {
                        best_c = i;
                    }
                }
                if cursors[best_c].cur_doc() < next_target {
                    cursors[best_c].advance_to(next_target, &mut stats);
                } else {
                    cursors[best_c].advance_one(&mut stats);
                }
                continue;
            }

            // 3. If first cursor is at pivot_doc, score pivot_doc; otherwise advance cursors[0] to pivot_doc.
            if cursors[0].cur_doc() == pivot_doc {
                let mut base_score = 0.0f64;
                for c in &mut cursors[..=p_end] {
                    if c.cur_doc() == pivot_doc {
                        base_score += c.surprisal;
                        c.advance_one(&mut stats);
                    }
                }

                // Apply tombstone, supersession, and facet_mask filter.
                let dead = tombstone.map_or(false, |t| t.is_dead(pivot_doc));
                if !dead {
                    if let Some(meta) = self.fact_meta(pivot_doc) {
                        let facet_ok = facet_filter
                            .map_or(true, |mask| (meta.facet_mask & mask) != 0);
                        if !meta.is_superseded() && facet_ok {
                            stats.docs_scored += 1;
                            let final_score = base_score * kind_weight(meta.kind());
                            let candidate = HeapHit {
                                dense_id: pivot_doc,
                                fact_id: meta.fact_id_hash,
                                score: final_score,
                            };
                            if heap.len() < top_k {
                                heap.push(candidate);
                                if heap.len() == top_k {
                                    theta = heap.peek().unwrap().score;
                                }
                            } else if let Some(worst) = heap.peek() {
                                if candidate.better_than(worst) {
                                    heap.pop();
                                    heap.push(candidate);
                                    theta = heap.peek().unwrap().score;
                                }
                            }
                        }
                    }
                }
            } else {
                // Advance cursors before pivot_doc to pivot_doc.
                for c in &mut cursors[..p_idx] {
                    if c.cur_doc() < pivot_doc {
                        c.advance_to(pivot_doc, &mut stats);
                    }
                }
            }
        }

        let mut results: Vec<BpackHit> = heap
            .into_iter()
            .map(|h| BpackHit {
                dense_id: h.dense_id,
                fact_id: h.fact_id,
                score: h.score,
            })
            .collect();
        results.sort_by(|a, b| {
            b.score
                .partial_cmp(&a.score)
                .unwrap_or(std::cmp::Ordering::Equal)
                .then_with(|| a.fact_id.cmp(&b.fact_id))
        });
        (results, stats)
    }

    /// Serialize selected dense fact IDs into a fixed-budget token pack
    /// directly from `TokenArena` (zero text re-tokenization).
    pub fn pack_tokens_within_budget(
        &self,
        hits: &[BpackHit],
        delimiter: TokenId,
        budget_tokens: usize,
    ) -> (Vec<u32>, Vec<TokenId>) {
        let mut selected = Vec::new();
        let mut out = Vec::new();
        for hit in hits {
            let toks = self.fact_tokens(hit.dense_id);
            let delim_cost = if selected.is_empty() { 0 } else { 1 };
            if out.len() + delim_cost + toks.len() > budget_tokens {
                continue;
            }
            if delim_cost == 1 {
                out.push(delimiter);
            }
            out.extend_from_slice(&toks);
            selected.push(hit.dense_id);
        }
        (selected, out)
    }
}

/// Min-heap wrapper so `BinaryHeap::peek` returns the lowest-ranked hit
/// (lowest score, or highest `fact_id` on tie).
#[derive(Clone, Copy, Debug)]
struct HeapHit {
    dense_id: u32,
    fact_id: FactId,
    score: f64,
}

impl HeapHit {
    fn better_than(&self, other: &Self) -> bool {
        match self
            .score
            .partial_cmp(&other.score)
            .unwrap_or(std::cmp::Ordering::Equal)
        {
            std::cmp::Ordering::Greater => true,
            std::cmp::Ordering::Less => false,
            std::cmp::Ordering::Equal => self.fact_id < other.fact_id,
        }
    }
}

impl PartialEq for HeapHit {
    fn eq(&self, other: &Self) -> bool {
        self.fact_id == other.fact_id && self.score.to_bits() == other.score.to_bits()
    }
}
impl Eq for HeapHit {}

impl PartialOrd for HeapHit {
    fn partial_cmp(&self, other: &Self) -> Option<std::cmp::Ordering> {
        Some(self.cmp(other))
    }
}

impl Ord for HeapHit {
    fn cmp(&self, other: &Self) -> std::cmp::Ordering {
        // Reverse order for min-heap: smaller score is "Greater" so it pops first.
        other
            .score
            .partial_cmp(&self.score)
            .unwrap_or(std::cmp::Ordering::Equal)
            .then_with(|| self.fact_id.cmp(&other.fact_id))
    }
}

/// Lazy cursor over Block-Max encoded postings for one term.
struct BlockCursor<'a> {
    data: &'a [u8],
    num_blocks: usize,
    block_idx: usize,
    block_offset: usize,
    global_max: f32,
    surprisal: f64,
    // Decoded current block state:
    decoded_block_idx: Option<usize>,
    block_docs: Vec<u32>,
    in_block_pos: usize,
    cur_block_last: u32,
    cur_block_max: f32,
    cur_block_next_off: usize,
    exhausted: bool,
}

impl<'a> BlockCursor<'a> {
    fn new(data: &'a [u8], num_blocks: usize, global_max: f32, surprisal: f64) -> Self {
        let mut c = Self {
            data,
            num_blocks,
            block_idx: 0,
            block_offset: 0,
            global_max,
            surprisal,
            decoded_block_idx: None,
            block_docs: Vec::with_capacity(BLOCK_SIZE),
            in_block_pos: 0,
            cur_block_last: 0,
            cur_block_max: 0.0,
            cur_block_next_off: 0,
            exhausted: num_blocks == 0,
        };
        if !c.exhausted {
            c.read_current_block_header();
            c.decode_current_block();
        }
        c
    }

    #[inline]
    fn has_doc(&self) -> bool {
        !self.exhausted
    }

    #[inline]
    fn cur_doc(&self) -> u32 {
        self.block_docs[self.in_block_pos]
    }

    fn read_current_block_header(&mut self) {
        if self.block_idx >= self.num_blocks || self.block_offset + 12 > self.data.len() {
            self.exhausted = true;
            return;
        }
        let off = self.block_offset;
        self.cur_block_last = read_u32_le(self.data, off);
        self.cur_block_max = f32::from_bits(read_u32_le(self.data, off + 4));
        let payload_len = read_u16_le(self.data, off + 10) as usize;
        self.cur_block_next_off = off + 12 + payload_len;
    }

    fn decode_current_block(&mut self) {
        if self.exhausted {
            return;
        }
        if self.decoded_block_idx == Some(self.block_idx) {
            return;
        }
        let off = self.block_offset;
        let count = read_u16_le(self.data, off + 8) as usize;
        let payload_len = read_u16_le(self.data, off + 10) as usize;
        let payload = &self.data[off + 12..off + 12 + payload_len];
        self.block_docs.clear();
        let mut pos = 0usize;
        let mut prev = 0u32;
        for i in 0..count {
            if let Some(delta) = read_varint(payload, &mut pos) {
                let doc = if i == 0 { delta } else { prev + delta };
                self.block_docs.push(doc);
                prev = doc;
            }
        }
        self.in_block_pos = 0;
        self.decoded_block_idx = Some(self.block_idx);
        if self.block_docs.is_empty() {
            self.exhausted = true;
        }
    }

    /// Shallowly inspect the block header covering `target_doc` without decoding
    /// intermediate blocks.
    fn shallow_block_for(&self, target_doc: u32, _stats: &mut SearchStats) -> Option<(f32, u32)> {
        if self.exhausted {
            return None;
        }
        let mut b_idx = self.block_idx;
        let mut off = self.block_offset;
        while b_idx < self.num_blocks && off + 12 <= self.data.len() {
            let last_doc = read_u32_le(self.data, off);
            let b_max = f32::from_bits(read_u32_le(self.data, off + 4));
            let payload_len = read_u16_le(self.data, off + 10) as usize;
            if last_doc >= target_doc {
                return Some((b_max, last_doc));
            }
            off += 12 + payload_len;
            b_idx += 1;
        }
        None
    }

    fn advance_one(&mut self, stats: &mut SearchStats) {
        if self.exhausted {
            return;
        }
        self.in_block_pos += 1;
        if self.in_block_pos < self.block_docs.len() {
            return;
        }
        self.block_idx += 1;
        self.block_offset = self.cur_block_next_off;
        if self.block_idx >= self.num_blocks {
            self.exhausted = true;
            return;
        }
        self.read_current_block_header();
        if !self.exhausted {
            stats.blocks_decoded += 1;
            self.decode_current_block();
        }
    }

    fn advance_to(&mut self, target_doc: u32, stats: &mut SearchStats) {
        if self.exhausted || self.cur_doc() >= target_doc {
            return;
        }
        // Skip whole blocks whose last_doc < target_doc without decoding.
        while !self.exhausted && self.cur_block_last < target_doc {
            self.block_idx += 1;
            self.block_offset = self.cur_block_next_off;
            stats.blocks_skipped += 1;
            if self.block_idx >= self.num_blocks {
                self.exhausted = true;
                return;
            }
            self.read_current_block_header();
        }
        if self.exhausted {
            return;
        }
        if self.decoded_block_idx != Some(self.block_idx) {
            stats.blocks_decoded += 1;
            self.decode_current_block();
        }
        // Binary search within current decoded block.
        let slice = &self.block_docs[self.in_block_pos..];
        match slice.binary_search(&target_doc) {
            Ok(rel) => self.in_block_pos += rel,
            Err(rel) => {
                self.in_block_pos += rel;
                if self.in_block_pos >= self.block_docs.len() {
                    self.advance_one(stats);
                }
            }
        }
    }
}


// ============================================================================
// U3: .bsrc Verbatim Source Sidecar (mmap) & High-Confidence Verbatim Promotion
// ============================================================================

const BSRC_MAGIC: [u8; 8] = *b"BSRC\x00\x01\x00\x00";
const BSRC_HEADER_LEN: usize = 24;

/// Zero-copy `mmap`-backed verbatim source text store (`.bsrc` sidecar).
/// Pairs with `.bpack` `FactMeta` byte spans `(span_start, span_end)` so
/// high-confidence facts can be promoted to exact verbatim excerpts on demand.
pub struct BsrcStore {
    backing: Backing,
    text_len: usize,
}

impl BsrcStore {
    /// Write UTF-8 verbatim source text to a `.bsrc` file with FNV-1a checksum.
    pub fn write(path: &Path, source_text: &str) -> io::Result<usize> {
        let bytes = source_text.as_bytes();
        let checksum = fnv1a(bytes);
        let mut buf = Vec::with_capacity(BSRC_HEADER_LEN + bytes.len());
        buf.extend_from_slice(&BSRC_MAGIC);
        buf.extend_from_slice(&(bytes.len() as u64).to_le_bytes());
        buf.extend_from_slice(&checksum.to_le_bytes());
        buf.extend_from_slice(bytes);
        std::fs::write(path, &buf)?;
        Ok(buf.len())
    }

    /// Open a `.bsrc` file via zero-copy `mmap` (on Unix) and verify magic + checksum.
    pub fn open(path: &Path) -> io::Result<Self> {
        let backing = mmap_readonly(path)?;
        Self::from_backing(backing)
    }

    pub fn from_bytes(bytes: Vec<u8>) -> io::Result<Self> {
        Self::from_backing(Backing::Owned(bytes))
    }

    fn from_backing(backing: Backing) -> io::Result<Self> {
        let slice = backing.as_slice();
        if slice.len() < BSRC_HEADER_LEN || slice[..8] != BSRC_MAGIC {
            return Err(io::Error::new(
                io::ErrorKind::InvalidData,
                "invalid .bsrc magic or truncated header",
            ));
        }
        let raw_text_len = u64::from_le_bytes(slice[8..16].try_into().unwrap());
        let expected_crc = u64::from_le_bytes(slice[16..24].try_into().unwrap());
        let Some(text_len) = usize::try_from(raw_text_len).ok() else {
            return Err(io::Error::new(
                io::ErrorKind::InvalidData,
                "overflow in .bsrc payload length",
            ));
        };
        let Some(payload_end) = BSRC_HEADER_LEN.checked_add(text_len) else {
            return Err(io::Error::new(
                io::ErrorKind::InvalidData,
                "overflow in .bsrc payload end",
            ));
        };
        if slice.len() < payload_end {
            return Err(io::Error::new(
                io::ErrorKind::InvalidData,
                "truncated .bsrc payload",
            ));
        }
        let payload = &slice[BSRC_HEADER_LEN..payload_end];
        if fnv1a(payload) != expected_crc {
            return Err(io::Error::new(
                io::ErrorKind::InvalidData,
                ".bsrc checksum mismatch",
            ));
        }
        if std::str::from_utf8(payload).is_err() {
            return Err(io::Error::new(
                io::ErrorKind::InvalidData,
                ".bsrc payload is not valid UTF-8",
            ));
        }
        Ok(Self { backing, text_len })
    }

    /// Borrow the entire verbatim source text with zero copies.
    pub fn as_str(&self) -> &str {
        let payload = &self.backing.as_slice()[BSRC_HEADER_LEN..BSRC_HEADER_LEN + self.text_len];
        // Validated as UTF-8 on open.
        unsafe { std::str::from_utf8_unchecked(payload) }
    }

    /// Slice a bounds- and char-boundary-checked verbatim excerpt.
    pub fn excerpt(&self, span: (usize, usize)) -> Option<&str> {
        let (s, e) = span;
        let full = self.as_str();
        if s < e && e <= full.len() && full.is_char_boundary(s) && full.is_char_boundary(e) {
            Some(&full[s..e])
        } else {
            None
        }
    }
}

impl Bpack {
    /// Pack top hits within `budget_tokens`, promoting the highest-confidence hit(s)
    /// to their exact verbatim source excerpt from `bsrc` whenever the verbatim span
    /// fits within the remaining token budget (U3).
    pub fn pack_with_verbatim_promotion<T: Tokenizer>(
        &self,
        tokenizer: &T,
        hits: &[BpackHit],
        budget_tokens: usize,
        bsrc: Option<&BsrcStore>,
        max_promoted: usize,
    ) -> Vec<TokenId> {
        let delim = tokenizer.delimiter();
        let mut out = Vec::new();
        let mut used = 0usize;
        let mut promoted = 0usize;
        let mut tok_buf = Vec::new();

        for hit in hits {
            let mut candidate_tokens: Option<Vec<TokenId>> = None;
            if promoted < max_promoted {
                if let Some(src) = bsrc {
                    if let Some(span) = self.fact_span(hit.dense_id) {
                        if let Some(excerpt) = src.excerpt(span) {
                            let enc = tokenizer.encode_text(excerpt);
                            if !enc.is_empty() {
                                let cost = enc.len() + usize::from(!out.is_empty());
                                if used + cost <= budget_tokens {
                                    candidate_tokens = Some(enc);
                                    promoted += 1;
                                }
                            }
                        }
                    }
                }
            }

            let toks: &[TokenId] = if let Some(ref c) = candidate_tokens {
                c.as_slice()
            } else {
                self.fact_tokens_into(hit.dense_id, &mut tok_buf);
                tok_buf.as_slice()
            };
            if toks.is_empty() {
                continue;
            }
            let cost = toks.len() + usize::from(!out.is_empty());
            if used + cost > budget_tokens {
                continue;
            }
            if !out.is_empty() {
                out.push(delim);
            }
            out.extend_from_slice(toks);
            used += cost;
        }
        out
    }
}

#[cfg(test)]
mod u3_tests {
    use super::*;
    use crate::index::Index;
    use crate::store::Store;
    use crate::tokenizer::O200kTokenizer;

    #[test]
    fn u3_bsrc_sidecar_roundtrip_and_verbatim_promotion() {
        let tok = O200kTokenizer::new();
        let source = "Reactor-7 nominal pressure is 14.82 MPa at 312.5 K under steady load.";
        let mut store = Store::new();
        let mut index = Index::new();
        crate::ingest::ingest_raw_facts(
            &mut store,
            &mut index,
            &tok,
            &[crate::ingest::RawFact {
                statement: "Reactor-7 nominal pressure spec".to_string(),
                source_span: (0, source.len()),
                aliases: vec![],
                title: None,
            }],
            "spec",
            20000,
        );

        let dir = std::env::temp_dir().join(format!("babelea_u3_{}", std::process::id()));
        let _ = std::fs::create_dir_all(&dir);
        let bpack_path = dir.join("test.bpack");
        let bsrc_path = dir.join("test.bsrc");

        write_bpack(&bpack_path, &store, &index, &tok, &BuildOptions::default()).unwrap();
        BsrcStore::write(&bsrc_path, source).unwrap();

        let pack = Bpack::open(&bpack_path).unwrap();
        let bsrc = BsrcStore::open(&bsrc_path).unwrap();
        assert_eq!(bsrc.as_str(), source);

        let qt = tok.encode_text("Reactor-7 nominal pressure");
        let (hits, _) = pack.search_block_max_wand(&qt, None, None, 5);
        assert!(!hits.is_empty());
        let promoted = pack.pack_with_verbatim_promotion(&tok, &hits, 200, Some(&bsrc), 1);
        let text = tok.decode(&promoted);
        assert!(text.contains("14.82 MPa"), "verbatim excerpt should be promoted, got: {text}");

        let _ = std::fs::remove_dir_all(&dir);
    }

    #[test]
    fn malformed_overflow_headers_return_invalid_data_without_panic() {
        // Malformed .bsrc with u64::MAX length
        let mut bad_bsrc = Vec::new();
        bad_bsrc.extend_from_slice(&BSRC_MAGIC);
        bad_bsrc.extend_from_slice(&u64::MAX.to_le_bytes());
        bad_bsrc.extend_from_slice(&0u64.to_le_bytes());
        assert!(BsrcStore::from_bytes(bad_bsrc).is_err());

        // Malformed .bmem with u64::MAX stem_dir_offset
        let mut bad_bmem = vec![0u8; 48];
        bad_bmem[..8].copy_from_slice(b"BMEM\x00\x02\x00\x00");
        bad_bmem[24..32].copy_from_slice(&u64::MAX.to_le_bytes());
        assert!(crate::memory::MappedMemoryPack::from_bytes(bad_bmem).is_err());
    }
}
