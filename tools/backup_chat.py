"""Back up a Claude Code session's chat as an OpenDocument text file, the
way Good Idea keeps its own: the user's messages and the replies, in order,
without tool calls or their output.

    python3 tools/backup_chat.py ~/.claude/projects/<project>/<session>.jsonl \
        "docs/Legato Creator backup DDMMYY.odt"

The transcript is the session's .jsonl under ~/.claude/projects/. The newest
is not always this session's, when others are open on the same folder: read
what comes out before committing it."""
import json, re, sys, zipfile
from xml.sax.saxutils import escape

src, out = sys.argv[1], sys.argv[2]
turns = []
stamps = []
for line in open(src):
    e = json.loads(line)
    t = e.get("type")
    if e.get("timestamp"):
        stamps.append(e["timestamp"][:10])
    if t not in ("user", "assistant") or e.get("isMeta"):
        continue
    c = e["message"]["content"]
    texts = [c] if isinstance(c, str) else [b["text"] for b in c if b.get("type") == "text"]
    for s in texts:
        s = re.sub(r"</?pasted_content[^>]*>\n?", "", s).strip()
        s = re.sub(r"<system-reminder>.*?</system-reminder>\n?", "", s, flags=re.S).strip()
        # system notices are not part of the conversation, nor is the summary
        # made when a long one is shortened (it quotes paths and private notes)
        if (not s or s.startswith(("[SYSTEM NOTIFICATION", "This session is being continued from",
                                    "Something went wrong while you were working."))
                or e.get("isCompactSummary") or s.startswith("<") or "worker process was restarted" in s
                or s.startswith("You've hit your") or s == "[Request interrupted by user]"):
            continue
        turns.append((t, s))

def para(style, s):
    return '<text:p text:style-name="%s">%s</text:p>' % (style, escape(s).replace("\t", "<text:tab/>"))

import datetime

def day(iso):
    return datetime.date.fromisoformat(iso)

# The dates the conversation ran over, from the transcript itself.
first, last = (day(min(stamps)), day(max(stamps))) if stamps else (datetime.date.today(),) * 2
if first == last:
    when = first.strftime("%-d %B %Y")
elif (first.year, first.month) == (last.year, last.month):
    when = "%d–%s" % (first.day, last.strftime("%-d %B %Y"))
else:
    when = "%s – %s" % (first.strftime("%-d %B %Y"), last.strftime("%-d %B %Y"))
body = [para("Title", "Legato Creator - chat backup, %s" % when)]
prev = None
for who, s in turns:
    if who != prev:
        body.append('<text:h text:style-name="Who" text:outline-level="2">%s</text:h>' % ("You" if who == "user" else "Claude"))
        prev = who
    for ln in s.split("\n"):
        body.append(para("You" if who == "user" else "Body", ln))

content = """<?xml version="1.0" encoding="UTF-8"?>
<office:document-content xmlns:office="urn:oasis:names:tc:opendocument:xmlns:office:1.0"
 xmlns:text="urn:oasis:names:tc:opendocument:xmlns:text:1.0"
 xmlns:style="urn:oasis:names:tc:opendocument:xmlns:style:1.0"
 xmlns:fo="urn:oasis:names:tc:opendocument:xmlns:xsl-fo-compatible:1.0" office:version="1.2">
<office:automatic-styles>
 <style:style style:name="Title" style:family="paragraph"><style:text-properties fo:font-size="18pt" fo:font-weight="bold"/></style:style>
 <style:style style:name="Who" style:family="paragraph"><style:paragraph-properties fo:margin-top="0.4cm"/><style:text-properties fo:font-size="12pt" fo:font-weight="bold"/></style:style>
 <style:style style:name="You" style:family="paragraph"><style:text-properties fo:font-style="italic"/></style:style>
 <style:style style:name="Body" style:family="paragraph"/>
</office:automatic-styles>
<office:body><office:text>
%s
</office:text></office:body></office:document-content>""" % "\n".join(body)

manifest = """<?xml version="1.0" encoding="UTF-8"?>
<manifest:manifest xmlns:manifest="urn:oasis:names:tc:opendocument:xmlns:manifest:1.0" manifest:version="1.2">
 <manifest:file-entry manifest:full-path="/" manifest:media-type="application/vnd.oasis.opendocument.text"/>
 <manifest:file-entry manifest:full-path="content.xml" manifest:media-type="text/xml"/>
</manifest:manifest>"""

with zipfile.ZipFile(out, "w") as z:
    z.writestr(zipfile.ZipInfo("mimetype"), "application/vnd.oasis.opendocument.text", compress_type=zipfile.ZIP_STORED)
    z.writestr("META-INF/manifest.xml", manifest, compress_type=zipfile.ZIP_DEFLATED)
    z.writestr("content.xml", content, compress_type=zipfile.ZIP_DEFLATED)
print(len(turns), "passages")
