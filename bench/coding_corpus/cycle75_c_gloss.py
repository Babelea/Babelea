#!/usr/bin/env python3
"""Cycle 75 C arpa/telnet.h purpose gloss (SPEC 12.75).

Self-authored gloss, same rule as cycles 47-74: written from
general C/telnet protocol knowledge, no external text copied
or consulted. Bounded scope, stated: the 172 arpa/telnet.h
subjects that carry no purpose fact yet (mechanical
enumeration in cycle75_audit.py). Nothing outside the named
scope is glossed. Sealed fresh15 (8 symptom queries inside
the scope) prices it; in-set prices dilution.

Option codes, commands and linemode special characters share
one authored description per value across their TELOPT_ /
command / SLC_ names; every other subject has its own
authored line.

Transform: read src facts, append one purpose fact per subject,
write out dir. Existing facts byte-unchanged; alias column
copied from the kind fact.

Usage: cycle75_c_gloss.py [src_facts] [out_dir]
"""
import re
import sys
from pathlib import Path

HERE = Path(__file__).parent
SRC = Path(sys.argv[1]) if len(sys.argv) > 1 else \
    HERE / "out-c-musl" / "facts.tsv"
OUT = (Path(sys.argv[2]) / "facts.tsv") if len(sys.argv) > 2 else \
    HERE / "out-c-musl-gloss75" / "facts.tsv"

# One authored description per telnet option value.
OPT = {
    "3270REGIME": "IBM 3270 regime terminal mode",
    "AUTHENTICATION": "authentication of the connecting user",
    "BINARY": "binary transmission of eight bit data",
    "BM": "byte macro negotiation",
    "DET": "data entry terminal mode",
    "ECHO": "echoing input back to the sender",
    "ENCRYPT": "encryption of the telnet session",
    "EOR": "end of record marking",
    "EXOPL": "extended options list",
    "LFLOW": "remote flow control of output",
    "LINEMODE": "client side line editing mode",
    "LOGOUT": "forced logout of the session",
    "NAMS": "negotiate about maximum message size",
    "NAOCRD": "negotiate about output carriage return disposition",
    "NAOFFD": "negotiate about output form feed disposition",
    "NAOHTD": "negotiate about output horizontal tab disposition",
    "NAOHTS": "negotiate about output horizontal tab stops",
    "NAOL": "negotiate about output line width",
    "NAOLFD": "negotiate about output line feed disposition",
    "NAOP": "negotiate about output page size",
    "NAOVTD": "negotiate about output vertical tab disposition",
    "NAOVTS": "negotiate about output vertical tab stops",
    "NAWS": "negotiating the terminal window size",
    "NEW_ENVIRON": "passing environment variables to the server",
    "OLD_ENVIRON": "passing environment variables in the old format",
    "OUTMRK": "output marking of the data stream",
    "RCP": "remote controlled transmission and echoing",
    "RCTE": "remote controlled transmission and echoing",
    "SGA": "suppressing the go ahead signal",
    "SNDLOC": "sending the terminal location",
    "STATUS": "reporting the status of negotiated options",
    "SUPDUP": "SUPDUP display protocol",
    "SUPDUPOUTPUT": "SUPDUP output protocol",
    "TM": "timing mark synchronisation",
    "TSPEED": "exchanging the terminal speed",
    "TTYLOC": "exchanging the terminal location",
    "TTYPE": "exchanging the terminal type name",
    "TUID": "exchanging the terminal user identification",
    "X3PAD": "X3 pad parameter negotiation",
    "XASCII": "extended ASCII character set",
    "XDISPLOC": "exchanging the X display location",
}

# One authored description per telnet command value.
CMD = {
    "ABORT": "aborting the current process output",
    "AO": "aborting output discarding pending output",
    "AYT": "asking whether the other end is still there",
    "BREAK": "sending a break signal to the other end",
    "DM": "data mark synchronising the stream after urgent data",
    "DO": "requesting the other end enable an option",
    "DONT": "requesting the other end disable an option",
    "EC": "erasing the last character typed",
    "EL": "erasing the whole current line",
    "EOR": "marking the end of a record",
    "GA": "go ahead signal for half duplex turn taking",
    "IAC": "interpret as command escape byte introducing a command",
    "IP": "interrupting the running process",
    "NOP": "no operation padding command",
    "SB": "starting option subnegotiation parameters",
    "SE": "ending option subnegotiation parameters",
    "SUSP": "suspending the current process",
    "SYNCH": "synchronising the stream discarding queued input",
    "WILL": "announcing willingness to enable an option",
    "WONT": "refusing to enable an option",
    "xEOF": "signalling end of file input",
}

# One authored description per linemode special character.
SLC = {
    "ABORT": "abort process special character",
    "ACK": "acknowledgement flag in a special character reply",
    "AO": "abort output special character",
    "AYT": "are you there special character",
    "BRK": "break special character",
    "CANTCHANGE": "level meaning the special character cannot change",
    "DEFAULT": "level meaning use the default special character",
    "EC": "erase character special character",
    "EL": "erase line special character",
    "EOF": "end of file special character",
    "EOR": "end of record special character",
    "EW": "erase word special character",
    "FLAGS": "mask of flag bits in a special character entry",
    "FLUSHIN": "flush input flag for a special character",
    "FLUSHOUT": "flush output flag for a special character",
    "FORW1": "first forwarding character ending a line",
    "FORW2": "second forwarding character ending a line",
    "FUNC": "mask extracting the function of a special character",
    "IP": "interrupt process special character",
    "LEVELBITS": "mask of level bits in a special character entry",
    "LNEXT": "literal next special character quoting the next byte",
    "NAME": "function-like macro naming a special character",
    "NAMELIST": "table of special character names",
    "NAMES": "array of special character name strings",
    "NAME_OK": "function-like macro testing a special character index",
    "NOSUPPORT": "level meaning the special character is unsupported",
    "RP": "reprint line special character",
    "SUSP": "suspend process special character",
    "SYNCH": "synchronise special character",
    "VALUE": "level meaning the special character value follows",
    "VARIABLE": "level meaning the special character is variable",
    "XOFF": "stop output flow control character",
    "XON": "start output flow control character",
}

OTHER = {
    "AUTHTYPE_CNT": "Count of known telnet authentication types",
    "AUTHTYPE_KERBEROS_V4": "Kerberos version 4 telnet authentication type",
    "AUTHTYPE_KERBEROS_V5": "Kerberos version 5 telnet authentication type",
    "AUTHTYPE_MINK": "MINK telnet authentication type",
    "AUTHTYPE_NAME": "Function-like macro naming a telnet authentication type",
    "AUTHTYPE_NAME_OK": "Function-like macro testing an authentication type index",
    "AUTHTYPE_NULL": "Null telnet authentication type meaning none",
    "AUTHTYPE_SPX": "SPX telnet authentication type",
    "AUTHTYPE_TEST": "Test telnet authentication type",
    "AUTH_HOW_MASK": "Mask of direction bits in telnet authentication",
    "AUTH_HOW_MUTUAL": "Mutual direction of telnet authentication",
    "AUTH_HOW_ONE_WAY": "One way direction of telnet authentication",
    "AUTH_WHO_CLIENT": "Client side identity in telnet authentication",
    "AUTH_WHO_MASK": "Mask of who bits in telnet authentication",
    "AUTH_WHO_SERVER": "Server side identity in telnet authentication",
    "ENCRYPT_CNT": "Count of known telnet encryption types",
    "ENCRYPT_DEC_KEYID": "Subnegotiation carrying the decryption key identifier",
    "ENCRYPT_ENC_KEYID": "Subnegotiation carrying the encryption key identifier",
    "ENCRYPT_END": "Subnegotiation ending telnet encryption",
    "ENCRYPT_IS": "Subnegotiation announcing the encryption type in use",
    "ENCRYPT_NAME": "Function-like macro naming a telnet encryption type",
    "ENCRYPT_NAME_OK": "Function-like macro testing an encryption type index",
    "ENCRYPT_REPLY": "Subnegotiation replying to an encryption request",
    "ENCRYPT_REQEND": "Subnegotiation requesting encryption end",
    "ENCRYPT_REQSTART": "Subnegotiation requesting encryption start",
    "ENCRYPT_START": "Subnegotiation starting telnet encryption",
    "ENCRYPT_SUPPORT": "Subnegotiation listing supported encryption types",
    "ENCTYPE_ANY": "Any telnet encryption type wildcard",
    "ENCTYPE_CNT": "Count of known telnet encryption type values",
    "ENCTYPE_DES_CFB64": "DES cipher feedback telnet encryption type",
    "ENCTYPE_DES_OFB64": "DES output feedback telnet encryption type",
    "ENCTYPE_NAME": "Function-like macro naming an encryption type value",
    "ENCTYPE_NAME_OK": "Function-like macro testing an encryption type value",
    "ENV_ESC": "Escape byte inside telnet environment variable values",
    "ENV_USERVAR": "User defined environment variable marker in telnet",
    "LFLOW_OFF": "Remote flow control turned off",
    "LFLOW_ON": "Remote flow control turned on",
    "LFLOW_RESTART_ANY": "Flow control restarting on any character",
    "LFLOW_RESTART_XON": "Flow control restarting only on XON",
    "LM_FORWARDMASK": "Linemode mask of forwarding character settings",
    "LM_MODE": "Linemode subnegotiation carrying the mode byte",
    "LM_SLC": "Linemode subnegotiation carrying special characters",
    "MODE_ACK": "Linemode mode acknowledgement bit",
    "MODE_ECHO": "Linemode mode bit for local echo",
    "MODE_EDIT": "Linemode mode bit for local line editing",
    "MODE_FLOW": "Linemode mode bit for flow control handling",
    "MODE_FORCE": "Linemode mode bit forcing the mode change",
    "MODE_INBIN": "Linemode mode bit for binary input",
    "MODE_LIT_ECHO": "Linemode mode bit for literal echo of special characters",
    "MODE_MASK": "Mask of linemode mode bits",
    "MODE_OUTBIN": "Linemode mode bit for binary output",
    "MODE_SOFT_TAB": "Linemode mode bit expanding tabs in software",
    "MODE_TRAPSIG": "Linemode mode bit trapping signals locally",
    "NEW_ENV_VALUE": "Value marker in new environment variable subnegotiation",
    "NEW_ENV_VAR": "Variable marker in new environment variable subnegotiation",
    "NSLC": "Count of linemode special character entries",
    "NTELOPTS": "Count of known telnet option codes",
    "OLD_ENV_VALUE": "Value marker in old environment variable subnegotiation",
    "OLD_ENV_VAR": "Variable marker in old environment variable subnegotiation",
    "TELCMD": "Function-like macro naming a telnet command byte",
    "TELCMD_FIRST": "First telnet command byte value",
    "TELCMD_LAST": "Last telnet command byte value",
    "TELCMD_OK": "Function-like macro testing a telnet command byte",
    "TELOPT": "Function-like macro naming a telnet option code",
    "TELOPT_FIRST": "First telnet option code value",
    "TELOPT_LAST": "Last telnet option code value",
    "TELOPT_OK": "Function-like macro testing a telnet option code",
    "TELQUAL_INFO": "Subnegotiation qualifier sending information unasked",
    "TELQUAL_IS": "Subnegotiation qualifier stating the current value",
    "TELQUAL_NAME": "Function-like macro naming a subnegotiation qualifier",
    "TELQUAL_REPLY": "Subnegotiation qualifier replying with a value",
    "TELQUAL_SEND": "Subnegotiation qualifier requesting the value",
    "authtype_names": "Table of telnet authentication type names",
    "encrypt_names": "Table of telnet encryption subnegotiation names",
    "enctype_names": "Table of telnet encryption type names",
    "slc_names": "Table of linemode special character names",
    "telcmds": "Table of telnet command names",
}


def gloss_for(tail):
    if tail.startswith("TELOPT_") and tail[7:] in OPT:
        return f"Telnet option code for {OPT[tail[7:]]}"
    if tail.startswith("SLC_") and tail[4:] in SLC:
        return f"Linemode {SLC[tail[4:]]}"
    if tail in CMD:
        return f"Telnet command byte for {CMD[tail]}"
    if tail in OTHER:
        return OTHER[tail]
    return None


def main() -> None:
    rows = [ln.rstrip("\n").split("\t")
            for ln in SRC.read_text().splitlines()]
    assert all(len(r) == 4 for r in rows)
    purpose = set()
    for kind, _t, stmt, _a in rows:
        m = re.match(r"^(\S+) purpose:", stmt)
        if kind == "purpose" and m:
            purpose.add(m.group(1))
    title_alias = {}
    for kind, title, stmt, alias in rows:
        m = re.match(r"^(\S+) is an? ", stmt)
        if kind == "kind" and title == "arpa/telnet" and m \
                and m.group(1) not in purpose:
            title_alias[m.group(1)] = (title, alias)
    gloss = {}
    for subj in title_alias:
        text = gloss_for(subj.split("::")[-1])
        assert text, subj
        gloss[subj] = text
    out = list(rows)
    for subj in sorted(gloss):
        title, alias = title_alias[subj]
        out.append(["purpose", title,
                    f"{subj} purpose: {gloss[subj]}.", alias])
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text("".join("\t".join(r) + "\n" for r in out))
    print(f"gloss75-c: base={len(rows)} gloss={len(gloss)} "
          f"total={len(out)}")


if __name__ == "__main__":
    main()
