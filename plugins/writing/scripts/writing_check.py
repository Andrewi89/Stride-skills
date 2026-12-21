#!/usr/bin/env python3
"""Local, read-only prose checks. Standard library only; no transcript access or network."""
import argparse
import json
import os
import re
import subprocess
import sys
from html.parser import HTMLParser
from pathlib import Path

# Hard findings are high-confidence house-style violations, not proof of AI authorship.
# Context-dependent words are warnings. Manual editorial review handles semantics.
# A follow-up clause that reports state, time or place ("it's still downloading") is a factual
# correction, not a reveal, so the reframe rules skip it.
FACTUAL = r"(?!\s+(?:still|already|now|in|on|at|from|under|being|going|been|due)\b)"
SUBJECT = r"(?:it(?:['’]s| is)|this is|that is|we are|we['’]re|you are|you['’]re)"
RULES = [
    ('error', 'dash', r'\u2014', 'Use a full stop, comma, colon or hyphen.'),
    ('error', 'reframe', r"\b" + SUBJECT + r"\s+not\s+(?:just\s+|about\s+)?[^.!?\n]{1,160}?[,;:]\s*(?:but\s+)?" + SUBJECT + r"\b" + FACTUAL, 'Remove the staged contrast. State the useful claim.'),
    ('error', 'reframe', r"\b(?:isn['’]t|aren['’]t|is not|are not)\s+(?:just\s+|about\s+|only\s+)?[^.!?\n]{1,100}?[,;:]\s*(?:but\s+)?(?:it['’]s|it is|this is|that is|they['’]re|they are)\b" + FACTUAL + r"|\b(?:not just|not only)\b[^.!?\n]{1,130}\bbut\b|\b(?:you|we|they)(?:['’]re| are)\s+not just\b|\b(?:this|it)\s+is\s+more than just\b|\b(?:it['’]s|it is)\s+about more than\b", 'State the positive claim directly.'),
    ('error', 'reframe', r"(?:^|(?<=[.!?]\s))(?:not|no)\s+[^.!?\n]{1,40}[.!?]\s+(?:just|instead|only)\b|(?:^|(?<=[.!?]\s))not\s+[^.!?\n]{1,40}[.!?]\s+" + SUBJECT + r"\b" + FACTUAL + r"|\bless\s+[^,.!?\n]{1,60},\s*more\b|(?:^|(?<=[.!?]\s))less\s+[^,.!?\n]{1,40}\.\s+more\b|\b(?:isn['’]t|aren['’]t|is not|are not)\s+(?:just\s+|about\s+)?[^.!?\n]{1,100}\.\s+(?:it['’]s|it is|this is|they['’]re|they are)\b" + FACTUAL + r"|\bisn['’]t the point\b", 'Remove the contrived reveal; preserve real factual corrections.'),
    ('error', 'filler', r"\b(?:here['’]s the thing|let['’]s dive in|let['’]s unpack|let that sink in|read that again|it(?:['’]s| is) worth noting|it is important to note that|in today['’]s fast-paced world|what actually matters|and that['’]s okay)\b", 'Start with the information, not the setup.'),
    ('error', 'assistant-chatter', r"^\s*(?:great (?:question|point|idea|catch)|certainly|absolutely|of course|happy to help|you['’]re (?:absolutely|completely|totally) right)\s*[!.,:]|\bhere['’]s (?:a|an|the) (?:comprehensive|complete|detailed|full|quick) (?:breakdown|overview|guide|summary|look)\b|\b(?:i )?hope this helps\b|\bfeel free to (?:reach out|ask|let me know)\b|\blet me know if you (?:have any (?:other |more |further )?questions|need anything else)\b", 'Cut the chatter and lead with the answer.'),
    ('error', 'hype', r"\b(?:unlock your (?:full )?potential|transformative journey|game[- ]changing experience|seamless experience|crush(?:ing)? it|awesome sauce|beast mode|revolutioni[sz]e the way you|embark on a journey|elevate your experience|let['’]s go{3,}|(?:thrilled|excited|delighted|proud) to (?:announce|share|unveil)|the future of [^.!?\n]{1,40} is here)\b", 'Use a specific benefit, fact or achievement.'),
    ('error', 'uk-spelling', r'(?<![-._/#])\b(?:favorite(?:s)?|behavior(?:s|al)?|personaliz(?:e|es|ed|ing|ation)|organiz(?:e|es|ed|ing|ation)|recogniz(?:e|es|ed|ing)|color(?:s|ed|ing)?|center(?:s|ed|ing)?|travel(?:ing|ed)|kilometer(?:s)?|gray|defense|zip code|sidewalk)\b(?![-_(:=]|\.\w)', 'Use UK English unless quoting or matching an explicitly requested locale.'),
    ('warning', 'punctuation', r'[!?]{2,}', 'Check whether repeated punctuation belongs to genuine conversational speech.'),
    ('warning', 'soft-reframe', r"\b(?:at first glance|on the surface|the real (?:win|story|question|problem)|the truth is|most people think|what if i told you)\b", 'Check for a staged contrast or manufactured insight.'),
    ('warning', 'generic-word', r'\b(?:delve|tapestry|leverage|synergy|seamless(?:ly)?|transformative|game[- ]changer|elevate|empower|supercharge|unprecedented|pivotal|holistic|robust|unlock|truly|deeply|genuinely|absolutely|incredibly|furthermore|moreover)\b', 'Check whether a plain, more specific word works. Keep literal technical terms.'),
    ('warning', 'us-idiom', r"\b(?:reach(?:ing)? out|touch(?:ing)? base|awesome|super (?:excited|easy|helpful)|(?<!-)gotten|circle back)\b", 'Check for an American or corporate idiom with a plain British alternative.'),
    ('warning', 'empty-closer', r"\b(?:that is the real win|that's the real win|the bottom line is|in conclusion)\b", 'Cut if it repeats the point or adds no useful information.'),
]
RULES = [(s, k, re.compile(p, re.I), fix) for s, k, p, fix in RULES]
PROSE = {'.md', '.mdx', '.txt', '.rst', '.adoc'}
CODE = {'.js', '.jsx', '.ts', '.tsx', '.py', '.swift', '.kt', '.vue', '.svelte'}
SKIP = {'.git', '.claude', '.agents', 'node_modules', 'vendor', 'dist', 'build', 'coverage', 'fixtures', 'tests', 'test', '__tests__', '__snapshots__', 'generated', 'assets', 'hooks', 'scripts'}
COPY_KEYS = re.compile(r'\b(?:title|subtitle|heading|headline|label|body|message|description|placeholder|alt|ariaLabel|accessibilityLabel|text|copy|caption|buttonText|errorMessage)\s*[:=]\s*$', re.I)
STRING = re.compile(r'''"(?:\\.|[^"\\])*"|'(?:\\.|[^'\\])*'|`(?:\\.|[^`\\])*`''', re.S)
INTERPOLATION = re.compile(r'\$\{(?:[^{}]|\{[^{}]*\})*\}|\{\{.*?\}\}|\{%.*?%\}', re.S)
INLINE_CODE = re.compile(r'`+[^`\n]+`+')
QUOTED = re.compile(r'"[^"\n]{3,}"|“[^”\n]{3,}”')
URL = re.compile(r'https?://[^\s<>]+')
EXAMPLE_PREFIX = re.compile(r'^\s*(?:[-*]\s+)?(?:\*\*)?(?:avoid|bad|before|banned(?: example)?|example of (?:slop|a violation)|quoted source)\s*[:：]', re.I)

def eligible(path):
    p = Path(path)
    return (p.suffix.lower() in PROSE | CODE | {'.html', '.htm', '.json', '.strings'}
            and not SKIP.intersection(p.parts)
            and p.name not in {'SKILL.md','CLAUDE.md','AGENTS.md','package.json','package-lock.json','tsconfig.json'}
            and 'skills' not in p.parts and not re.search(r'(?:\.test|\.spec|\.config)\.', p.name))


def prose_segments(text):
    """Read prose in paragraph-sized units. Ignore fenced code, inline code and explicit examples."""
    fence = None
    parts = []
    current = []
    def flush():
        if current:
            parts.append(' '.join(current))
            current.clear()
    for line in text.splitlines():
        mark = re.match(r'^\s*(`{3,}|~{3,})', line)
        if mark:
            flush()
            if not fence: fence = mark.group(1)[0]
            elif fence == mark.group(1)[0]: fence = None
            continue
        if fence: continue
        if not line.strip() or line.lstrip().startswith('>') or EXAMPLE_PREFIX.match(line):
            flush()
            continue
        if re.match(r'^\s*(?:#{1,6}\s|[-*]\s|\d+\.\s|\|)', line): flush()
        # Do not treat a Markdown link destination or code identifier as prose.
        line = re.sub(r'\]\([^)]*\)', ']', line)
        line = URL.sub('', INLINE_CODE.sub('', line))
        line = QUOTED.sub('', line)
        line = re.sub(r'^\s*(?:#{1,6}\s|[-*]\s|\d+\.\s)', '', line)
        line = line.replace('**', '').replace('__', '')
        if line.strip(): current.append(line.strip())
    flush()
    return parts


class VisibleHTML(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.hidden = []
        self.values = []
        self.buf = []
    def flush(self):
        if self.buf:
            self.values.append(' '.join(self.buf)); self.buf = []
    def handle_starttag(self, tag, attrs):
        if tag in {'script','style','code','pre'}:
            self.flush(); self.hidden.append(tag); return
        if self.hidden: return
        if tag in {'p','div','h1','h2','h3','li','br','td','button'}: self.flush()
        for key, value in attrs:
            if key in {'alt','title','placeholder','aria-label','aria-description'} and value:
                self.values.append(value)
    def handle_endtag(self, tag):
        if self.hidden:
            if tag == self.hidden[-1]: self.hidden.pop()
        elif tag in {'p','div','h1','h2','h3','li','td','button'}: self.flush()
    def handle_data(self, data):
        if not self.hidden and data.strip(): self.buf.append(data.strip())


def extract(text, path):
    ext = Path(path).suffix.lower()
    if ext in PROSE: return prose_segments(text)
    if ext in {'.html','.htm'}:
        parser = VisibleHTML(); parser.feed(text); parser.flush()
        return [INTERPOLATION.sub(' ', v) for v in parser.values]
    if ext == '.json':
        # Only explicit localisation/copy files. Other JSON is usually configuration or data.
        if not re.search(r'(?:^|[/_.-])(?:locales?|i18n|translations?|copy|messages?|strings)(?:[/_.-]|$)', path, re.I): return []
        try: obj = json.loads(text)
        except ValueError: return []
        def walk(v):
            if isinstance(v, str): yield v
            elif isinstance(v, dict):
                for x in v.values(): yield from walk(x)
            elif isinstance(v, list):
                for x in v: yield from walk(x)
        return list(walk(obj))
    if ext in CODE | {'.strings'}:
        values = []
        # Conservative: inspect only clearly copy-bearing assignments and JSX text.
        # This is a lexical heuristic, not a compiler. Explicit copy files can be checked with --text.
        clean = re.sub(r'/\*.*?\*/|<!--.*?-->|(?m:^[ \t]*(?://|#)[^\n]*$)', '', text, flags=re.S)
        clean = re.sub(r'<(?:style|script)\b[^>]*>.*?</(?:style|script)>', '', clean, flags=re.S|re.I)
        for m in STRING.finditer(clean):
            before = clean[max(0,m.start()-120):m.start()]
            after = clean[m.end():]
            if re.match(r'\s*:', after): continue
            if ext != '.strings' and not COPY_KEYS.search(before): continue
            v = INTERPOLATION.sub(' ', m.group()[1:-1]).replace('\\n',' ').replace("\\'", "'").replace('\\"','"')
            if re.fullmatch(r'[\w./:@#-]+', v) or re.match(r'^(?:https?://|/|#)', v): continue
            if re.fullmatch(r'(?:[a-z-]+\s*:\s*[^;]+;?\s*)+', v): continue
            values.append(v)
        values.extend(m.group(1) for m in re.finditer(r'>\s*([^<>{}\n]+?)\s*</[A-Za-z]', clean))
        return values
    return []


def lint(text, locale='en-GB'):
    findings = []
    for sev, rule, rx, fix in RULES:
        if rule == 'uk-spelling' and locale != 'en-GB': continue
        for match in rx.finditer(text):
            if rule == 'uk-spelling' and match.group()[0].isupper() and not re.search(r'(?:^|[.!?]\s+)$', text[:match.start()]):
                continue
            findings.append((sev, rule, match.group()[:120], fix))
    return list(dict.fromkeys(findings))


def review(values, locale):
    return list(dict.fromkeys(i for v in values for i in lint(v, locale)))


def report(findings):
    return '\n'.join(f'{sev.upper()} [{rule}]: {found!r}. {fix}' for sev,rule,found,fix in findings[:20])


def hard(findings): return any(i[0] == 'error' for i in findings)


def tool_edits(payload):
    tool = payload.get('tool_input') or {}
    path = str(tool.get('file_path') or '')
    cwd = str(payload.get('cwd') or '')
    if cwd and path.startswith(cwd.rstrip('/') + '/'): path = path[len(cwd.rstrip('/')) + 1:]
    if not eligible(path): return []
    if payload.get('tool_name') == 'Write': return extract(str(tool.get('content') or ''), path)
    edits = tool.get('edits') or [tool]
    return [v for edit in edits for v in extract(str(edit.get('new_string') or ''), path)]


REMINDER = ('Apply anti-slop-writing to prose, including chat replies. Lead with the useful point; '
            'UK English by default; no em dashes, contrived not-X/it-is-Y reframes, fake enthusiasm, '
            'unnecessary setups or closers. Preserve facts and the intended voice. Read aloud before finishing.')


def hook(payload, locale):
    event = payload.get('hook_event_name')
    if event == 'SessionStart':
        print(json.dumps({'hookSpecificOutput': {'hookEventName': event, 'additionalContext': REMINDER}})); return 0
    if event == 'PostToolUse':
        found = review(tool_edits(payload), locale)
        if found:
            print(json.dumps({'hookSpecificOutput': {'hookEventName': event, 'additionalContext': 'Writing review:\n'+report(found)+'\nFix genuine copy findings, not code or quotations.'}}))
        return 0
    if event == 'Stop':
        found = review(prose_segments(str(payload.get('last_assistant_message') or '')), locale)
        if not hard(found): return 0
        msg = 'Writing review:\n'+report(found)
        if hard(found) and not payload.get('stop_hook_active'):
            # A JSON block, unlike exit 2, isn't shown to the user as a hook error.
            print(json.dumps({'decision': 'block', 'reason': msg+'\nRewrite genuine violations. Preserve facts, exact quotations and requested locale. Return the corrected answer, not a review report.'}))
            return 0
        # One retry only: never trap the user on an ambiguous expression or exact quotation.
        print(json.dumps({'systemMessage': msg+'\nReview remaining findings.'})); return 0
    return 0


def staged(locale):
    """Opt-in gate: inspect staged added lines only, not unstaged files or existing prose."""
    diff = subprocess.check_output(['git','diff','--cached','--no-ext-diff','--no-color','--unified=0'], text=True)
    path, lines, findings = '', [], []
    def flush():
        if path and eligible(path) and lines:
            for finding in review(extract('\n'.join(lines), path), locale):
                findings.append((path, finding))
        lines.clear()
    for line in diff.splitlines():
        if line.startswith('diff --git '): flush(); path = ''
        elif line.startswith('+++ '):
            flush(); path = line[6:] if line.startswith('+++ b/') else ''
        elif line.startswith('@@ '): flush()
        elif line.startswith('+'): lines.append(line[1:])
    flush()
    for name, finding in findings: print(f'{name}: {report([finding])}')
    return 1 if any(i[0]=='error' for _,i in findings) else 0


def main():
    p = argparse.ArgumentParser(description=__doc__)
    modes = p.add_mutually_exclusive_group(required=True)
    modes.add_argument('--hook', action='store_true')
    modes.add_argument('--text', action='store_true', help='Check known prose from stdin')
    modes.add_argument('--staged', action='store_true', help='Check staged added lines in Git')
    p.add_argument('--locale', default=os.environ.get('STRIDE_WRITING_LOCALE','en-GB'))
    args = p.parse_args()
    if args.hook:
        try: return hook(json.load(sys.stdin), args.locale)
        except (OSError, ValueError, TypeError) as exc:
            print(json.dumps({'systemMessage': f'Writing hook could not check this event: {exc}'})); return 0
    if args.staged: return staged(args.locale)
    found = review(prose_segments(sys.stdin.read()), args.locale)
    print(report(found) or 'No writing findings.')
    return int(hard(found))

if __name__ == '__main__': sys.exit(main())
