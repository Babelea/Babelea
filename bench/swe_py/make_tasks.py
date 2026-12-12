# Authored localization tasks for bench/swe_py (cycle 22).
# symptom: names neither gold symbol nor gold file (checked below).
# named: names the gold symbol (dotted or bare, as Python issues do).
# caller: names a caller, gold is its callee; edge must exist in the
# conservative (--no-unique-method) edge set (checked below).
tasks = [
 # --- symptom 24 ---
 ("s01","symptom","email/utils.py","email::utils::parseaddr",
  "Bug: extracting the real name and address from a single header value mishandles a display name containing a comma inside quotes, returning the quoted fragment as part of the address. The single-address extraction should respect quoted strings when splitting name from addr-spec."),
 ("s02","symptom","email/utils.py","email::utils::formataddr",
  "Bug: building a header value from a (realname, address) pair does not quote a realname containing special characters, producing an invalid header. The pair formatter should quote the display name when it contains specials and encode non-ASCII names."),
 ("s03","symptom","email/utils.py","email::utils::make_msgid",
  "Bug: generated message identifiers collide when many are created in the same process within one second. The identifier generator should mix in randomness and a counter so each value is unique, and honor an explicit domain argument."),
 ("s04","symptom","email/utils.py","email::utils::parsedate_to_datetime",
  "Bug: converting a Date header string to an aware datetime drops the timezone offset for obsolete zone names like EST. The conversion should map obsolete zone names to fixed offsets and return a naive datetime only for -0000."),
 ("s05","symptom","email/feedparser.py","email::feedparser::FeedParser::close",
  "Bug: after feeding a message in chunks, finishing the parse returns a tree missing the final part when the input ends without a trailing newline. Finalizing should flush any buffered partial line before assembling the root message object."),
 ("s06","symptom","email/generator.py","email::generator::Generator::flatten",
  "Bug: writing a message tree to an output file mangles the Unix-from separator line when the message has one. Serializing the tree should emit the envelope line first and then each part under its boundary."),
 ("s07","symptom","email/message.py","email::message::Message::get_payload",
  "Bug: retrieving a part's content with decoding enabled returns the raw transfer-encoded bytes for quoted-printable parts instead of the decoded bytes. Content retrieval should apply the content-transfer-encoding decoding when asked."),
 ("s08","symptom","email/message.py","email::message::Message::attach",
  "Bug: adding a subpart to a message whose payload is still a plain string corrupts the payload instead of converting it to a list of parts. Adding a part should turn a non-multipart payload into a multipart list first."),
 ("s09","symptom","email/header.py","email::header::decode_header",
  "Bug: splitting a header value into (decoded bytes, charset) pairs fails on encoded words split across folded lines. The header decoding should unfold continuation lines before scanning for encoded words."),
 ("s10","symptom","email/charset.py","email::charset::Charset::body_encode",
  "Bug: encoding a body string for a charset whose body encoding is quoted-printable produces base64 instead. Body encoding should consult the charset's registered body encoding preference before converting to bytes."),
 ("s11","symptom","email/encoders.py","email::encoders::encode_base64",
  "Bug: applying base64 transfer encoding to a part leaves a stale Content-Transfer-Encoding header from a previous encoding. The encoder should replace any existing transfer-encoding header after encoding the payload."),
 ("s12","symptom","email/contentmanager.py","email::contentmanager::get_text_content",
  "Bug: retrieving text content from a part with an unknown charset raises instead of falling back to replacement characters when errors are set to replace. Text retrieval should decode the payload using the part charset with the requested error handling."),
 ("s13","symptom","email/iterators.py","email::iterators::typed_subpart_iterator",
  "Bug: iterating only the subparts matching a given MIME type yields the container itself when its type matches. The typed iteration should yield matching subparts of the tree, optionally including the root only when it is a leaf."),
 ("s14","symptom","email/_parseaddr.py","email::_parseaddr::mktime_tz",
  "Bug: turning a parsed date tuple with a timezone offset into a POSIX timestamp is off by the offset sign. The conversion should subtract the zone offset from the local time tuple."),
 ("s15","symptom","email/quoprimime.py","email::quoprimime::body_encode",
  "Bug: quoted-printable encoding of a body wraps lines in the middle of a multi-byte character escape sequence. The encoder should wrap at the maximum line length without splitting an =XX escape."),
 ("s16","symptom","email/base64mime.py","email::base64mime::body_encode",
  "Bug: base64 encoding of a body string produces one very long line instead of wrapping at 76 characters. The encoder should insert line breaks at the maximum line length."),
 ("s17","symptom","email/_encoded_words.py","email::_encoded_words::encode",
  "Bug: writing a header word chooses quoted-printable even when base64 would be shorter for mostly non-ASCII text. The header-word writer should pick whichever content-transfer scheme produces the shorter result."),
 ("s18","symptom","email/policy.py","email::policy::EmailPolicy::header_fetch_parse",
  "Bug: fetching a header under the modern policy returns the raw string instead of a structured header object for address headers. Header fetching should parse the stored value into the registry's header class."),
 ("s19","symptom","email/_policybase.py","email::_policybase::_PolicyBase::clone",
  "Bug: deriving a new policy with one attribute overridden also resets other attributes that were set on the original. Deriving should copy the current attribute values and apply only the specified overrides."),
 ("s20","symptom","email/mime/text.py","email::mime::text::MIMEText::__init__",
  "Bug: constructing a text part with a non-ASCII body and no explicit charset fails to pick a charset that can represent the text. Text part construction should choose a suitable charset and set the content type accordingly."),
 ("s21","symptom","email/mime/multipart.py","email::mime::multipart::MIMEMultipart::__init__",
  "Bug: constructing a multipart container does not generate a boundary when none is supplied in the parameters. Multipart construction should create a unique boundary string and store it as a parameter."),
 ("s22","symptom","email/parser.py","email::parser::BytesParser::parsebytes",
  "Bug: parsing a complete message from a bytes object loses surrogate-escaped bytes in headers. Bytes parsing should decode with surrogateescape so arbitrary bytes round-trip."),
 ("s23","symptom","email/headerregistry.py","email::headerregistry::Address::addr_spec",
  "Bug: the address specification property of a structured address drops the route part and mangles a quoted local part. It should return the local part at the domain, quoting the local part when needed."),
 ("s24","symptom","email/message.py","email::message::MIMEPart::get_content",
  "Bug: asking a part for its decoded content returns bytes for a text part instead of a string. Content access should dispatch on the content type and return text for text parts, bytes otherwise."),
 # --- named 12 ---
 ("n01","named","email/message.py","email::message::Message::get_content_type",
  "Message.get_content_type returns 'text/plain' for a part whose Content-Type header has an uppercase maintype. It should lower-case the maintype and subtype and fall back to the default type when the header is missing."),
 ("n02","named","email/utils.py","email::utils::getaddresses",
  "getaddresses drops addresses after a group terminator semicolon. Fix the address list parsing so group members and following mailboxes are all returned."),
 ("n03","named","email/generator.py","email::generator::Generator::_handle_multipart",
  "Generator._handle_multipart writes the epilogue before the closing boundary when the payload list is empty. The multipart handler should emit preamble, parts, closing boundary, then epilogue in order."),
 ("n04","named","email/feedparser.py","email::feedparser::BufferedSubFile::push",
  "BufferedSubFile.push loses data when a push ends exactly at a line boundary. The buffered file should keep the partial line until the next push completes it."),
 ("n05","named","email/header.py","email::header::Header::encode",
  "Header.encode folds long encoded words at a byte offset that splits a multi-byte character. Header encoding should fold between encoded words within the maximum line length."),
 ("n06","named","email/contentmanager.py","email::contentmanager::ContentManager::set_content",
  "ContentManager.set_content does not clear existing content headers before setting new content, leaving a stale Content-Type. It should clear the part first and dispatch to the registered set handler."),
 ("n07","named","email/_header_value_parser.py","email::_header_value_parser::get_encoded_word",
  "get_encoded_word accepts an encoded word with an empty charset and registers no defect. The encoded-word parser should validate charset, encoding, and encoded text."),
 ("n08","named","email/message.py","email::message::EmailMessage::set_content",
  "EmailMessage.set_content with a string and subtype html sets maintype text but forgets the charset parameter. Fix the convenience setter to pass charset through to the part."),
 ("n09","named","email/utils.py","email::utils::collapse_rfc2231_value",
  "collapse_rfc2231_value returns the raw tuple for a parameter split across continuations with a charset. It should join continuation segments and decode using the declared charset and language."),
 ("n10","named","email/charset.py","email::charset::add_charset",
  "add_charset does not record the header encoding preference, so later header encoding ignores it. Registering a charset should store header and body encoding choices in the global registry."),
 ("n11","named","email/_policybase.py","email::_policybase::Policy::handle_defect",
  "Policy.handle_defect raises for defects even when raise_on_defect is false. It should either raise or register the defect on the object depending on the policy flag."),
 ("n12","named","email/iterators.py","email::iterators::body_line_iterator",
  "body_line_iterator yields lines with the transfer encoding still applied for base64 parts. It should decode each part payload before splitting into lines."),
 # --- caller 12 (caller named, gold = callee) ---
 ("c01","caller","email/parser.py","email::parser::Parser::parsestr",
  "BytesParser.parsebytes produces headers with surrogates in the wrong places compared to parsing the same text directly. The text parsing entry point it delegates to should be checked for how it feeds lines to the parser."),
 ("c02","caller","email/generator.py","email::generator::Generator::flatten",
  "Message.as_string mangles a multipart message whose parts contain non-ASCII text. The tree serialization routine it calls should be fixed to respect each part's charset."),
 ("c03","caller","email/contentmanager.py","email::contentmanager::ContentManager::_find_set_handler",
  "ContentManager.set_content raises KeyError for a maintype with a registered wildcard handler. The handler lookup it uses should fall back to the maintype wildcard and then the default handler."),
 ("c04","caller","email/_parseaddr.py","email::_parseaddr::parsedate_tz",
  "parsedate returns a tuple with the wrong year for two-digit years in obsolete date formats. The extended tuple conversion underneath should apply the RFC 2822 year windowing."),
 ("c05","caller","email/header.py","email::header::Header::append",
  "make_header loses the charset of the second segment when building a header from decoded pairs. The segment-adding method it calls should record each segment's charset."),
 ("c06","caller","email/charset.py","email::charset::Charset::_get_encoder",
  "Charset.header_encode uses the body encoder for header text when the charset has distinct preferences. The encoder selection helper should return the header encoder."),
 ("c07","caller","email/message.py","email::message::MIMEPart::_find_body",
  "MIMEPart.get_body returns a text part even when preferencelist asks for html only. The body search it delegates to should respect the preference order and skip non-matching parts."),
 ("c08","caller","email/contentmanager.py","email::contentmanager::_encode_base64",
  "set_bytes_content produces payload lines longer than 76 characters. The base64 encoding helper it calls should wrap lines and set the transfer-encoding header."),
 ("c09","caller","email/generator.py","email::generator::Generator::_write_lines",
  "Generator._handle_text collapses blank lines at the start of a part body. The line-writing helper should preserve leading blank lines while normalizing line endings."),
 ("c10","caller","email/quoprimime.py","email::quoprimime::header_decode",
  "decode_header returns still-encoded text for Q-encoded words with underscores. The quoted-printable header decoding routine underneath should convert underscores to spaces."),
 ("c11","caller","email/charset.py","email::charset::Charset::body_encode",
  "Message.set_charset re-encodes the payload with the wrong transfer encoding for the new charset. The charset body encoding it invokes should be consulted."),
 ("c12","caller","email/parser.py","email::parser::Parser",
  "message_from_string ignores the policy argument when constructing the object that does the work, so a custom policy has no effect. The class it instantiates should receive the policy and factory."),
]
# c01/c12 share gold; keep both (different callers) is fine but prefer
# distinct golds: c12 gold stays parsestr (edge HeaderParser.parsestr ->
# Parser.parsestr). Distinctness is not required; caller differs.

syms = {}
for line in open("bench/swe_py/symbols.tsv"):
    q, kind, f, ln, name = line.rstrip("\n").split("\t")
    syms[q] = (kind, f, name)
base_edges = set()
for line in open("/tmp/pyatom_base/edges.tsv"):
    c, d, t, f = line.rstrip("\n").split("\t")
    base_edges.add((c, d))
callers = {
 "c01":"email::parser::BytesParser::parsebytes",
 "c02":"email::message::Message::as_string",
 "c03":"email::contentmanager::ContentManager::set_content",
 "c04":"email::_parseaddr::parsedate",
 "c05":"email::header::make_header",
 "c06":"email::charset::Charset::header_encode",
 "c07":"email::message::MIMEPart::get_body",
 "c08":"email::contentmanager::set_bytes_content",
 "c09":"email::generator::Generator::_handle_text",
 "c10":"email::header::decode_header",
 "c11":"email::message::Message::set_charset",
 "c12":"email::message_from_string",
}
for tid, cat, gf, gs, issue in tasks:
    assert gs in syms, (tid, gs)
    assert syms[gs][1] == gf, (tid, gs, syms[gs][1], gf)
    assert gf not in issue, tid
    if cat == "symptom":
        assert syms[gs][2].lower() not in issue.lower(), (tid, syms[gs][2])
    if cat == "caller":
        assert (callers[tid], gs) in base_edges, (tid, callers[tid], gs)
        assert syms[gs][2].lower() not in issue.lower(), (tid, syms[gs][2])
with open("bench/swe_py/tasks.tsv", "w") as f:
    f.write("id\tcategory\tgold_file\tgold_symbol\tissue\n")
    for t in tasks:
        f.write("\t".join(t) + "\n")
print("tasks", len(tasks), "ok")
