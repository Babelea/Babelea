//! Core data types: the atomic fact as stored in token space.

/// Token identifier in the paired tokenizer's vocabulary.
/// The pack delimiter is declared per tokenizer binding
/// (`tokenizer::Tokenizer::delimiter`), not fixed here.
pub type TokenId = u32;

/// Days since the Unix epoch. All dates are stored resolved to absolute
/// days at write time; relative dates never enter the store.
pub type Day = i64;

/// Stable fact identifier, derived from the fact's token block content.
pub type FactId = u64;

/// A fact stored as one independently tokenized block.
///
/// The block is tokenized on its own at ingest, so its token sequence is
/// invariant: it never changes with position or neighbouring facts.
#[derive(Clone, Debug, PartialEq, Eq)]
pub struct TokenBlock {
    pub tokens: Vec<TokenId>,
}

impl TokenBlock {
    pub fn len(&self) -> usize {
        self.tokens.len()
    }
    pub fn is_empty(&self) -> bool {
        self.tokens.is_empty()
    }
}

/// Kind of a fact, used for typed-term weighting at retrieval time.
#[derive(Clone, Copy, Debug, PartialEq, Eq, Hash)]
pub enum FactKind {
    Assertion,
    Event,
    Preference,
    Instruction,
}

/// Kind of an entity mention, used for typed-term weighting.
#[derive(Clone, Copy, Debug, PartialEq, Eq, Hash)]
pub enum EntityKind {
    Person,
    Place,
    Date,
    Number,
    Organization,
    Other,
}

/// A typed entity mention inside a fact.
#[derive(Clone, Debug, PartialEq, Eq)]
pub struct Entity {
    /// Surface form as it appeared at the ingest boundary.
    pub surface: String,
    pub kind: EntityKind,
    /// Token ids of the surface form in the paired tokenizer.
    pub token_ids: Vec<TokenId>,
}

/// Reference back to the verbatim source a fact was atomized from.
#[derive(Clone, Debug, PartialEq, Eq)]
pub struct SourceRef {
    /// Source pack identifier.
    pub pack: String,
    /// Byte span (start, end) of the source text this fact came from.
    pub span: (usize, usize),
}

/// One atomic fact in the store.
#[derive(Clone, Debug)]
pub struct Fact {
    pub id: FactId,
    pub block: TokenBlock,
    pub entities: Vec<Entity>,
    pub kind: FactKind,
    /// Validity interval of the claim (valid time), resolved at write time.
    pub valid_from: Option<Day>,
    pub valid_to: Option<Day>,
    /// When the fact entered the store (record time).
    pub recorded_at: Day,
    /// Supersession links. A fact with `superseded_by` set is never packed.
    pub supersedes: Option<FactId>,
    pub superseded_by: Option<FactId>,
    /// Subject key for automatic supersession (draft rule, see
    /// `ingest`): the surface of the fact's first entity in text order,
    /// or the statement's first whitespace-delimited token when the
    /// fact has no entities.
    pub subject: Option<String>,
    pub source: SourceRef,
    /// Index surface in token space: the block's own tokens plus synonyms
    /// and paraphrase tokens added at write time.
    pub surface_tokens: Vec<TokenId>,
}

impl Fact {
    /// Cost of this fact against a token budget, in exact tokens.
    pub fn token_len(&self) -> usize {
        self.block.len()
    }
}

/// FNV-1a hash, used for content-derived ids and the naive test tokenizer.
pub fn fnv1a(bytes: &[u8]) -> u64 {
    let mut hash: u64 = 0xcbf2_9ce4_8422_2325;
    for &b in bytes {
        hash ^= b as u64;
        hash = hash.wrapping_mul(0x0000_0100_0000_01b3);
    }
    hash
}

/// Derive a fact id from its token block.
pub fn fact_id_for(block: &TokenBlock) -> FactId {
    let mut bytes = Vec::with_capacity(block.tokens.len() * 4);
    for t in &block.tokens {
        bytes.extend_from_slice(&t.to_le_bytes());
    }
    fnv1a(&bytes)
}
