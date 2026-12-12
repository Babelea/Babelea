"""Cycle 41 variant: name-split alias registrations for the
purpose-less Java/C++ patches (license-safe: derived from the
subject name only, no purpose prose). Adds one alias per fact
whose subject contains a camelCase or snake_case component:
the subject components split into plain words, lowercased
(e.g. java.io.BufferedInputStream::readAllBytes ->
"java io buffered input stream read all bytes";
std::filesystem::create_directories ->
"std filesystem create directories").
Statements unchanged; index surface only, like alias_expand.
Usage: cycle41_split_alias.py <in facts.tsv> <out facts.tsv>
"""
import re, sys

def split_words(subject):
    words = []
    for comp in re.split(r'::|[./]', subject):
        for piece in comp.split('_'):
            # camelCase / acronym boundaries
            parts = re.findall(r'[A-Z]+(?=[A-Z][a-z])|[A-Z]?[a-z]+|[A-Z]+|[0-9]+', piece)
            words.extend(p.lower() for p in parts if p)
    return words

inp, outp = sys.argv[1], sys.argv[2]
added = total = 0
with open(inp) as f, open(outp, 'w') as out:
    for line in f:
        total += 1
        fields = line.rstrip('\n').split('\t')
        if len(fields) >= 4 and fields[3]:
            subject = fields[3].split(';')[0].split('=')[0]
            words = split_words(subject)
            alias_text = ' '.join(words)
            existing = {a.split('=', 1)[1].lower() for a in fields[3].split(';') if '=' in a}
            # only register when splitting actually adds surface
            naive = ' '.join(re.split(r'::|[./]', subject)).lower()
            if alias_text and alias_text != naive and alias_text not in existing:
                fields[3] += f';{subject}={alias_text}'
                added += 1
        out.write('\t'.join(fields) + '\n')
print(f'{inp}: {added}/{total} facts gained a split alias')
