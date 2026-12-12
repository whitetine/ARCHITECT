r"""把 wiki/ 中所有 ```lang src=路徑#區域 的程式碼區塊改寫為範例檔目前的區域內容（範例檔為準）。

用法：.venv\Scripts\python scripts/resync_wiki_code.py .
改寫後須重新執行 scripts/verify_examples.py，網站才會顯示「已驗證」。
"""
import re, sys
from pathlib import Path
root = Path(sys.argv[1]); sys.path.insert(0, str(root / "scripts")); import wikilib as W
FENCE = re.compile(r"^```(?P<info>[^\n]*\bsrc=(?P<src>[^\s#]+)#(?P<reg>[\w.-]+)[^\n]*)\n(?P<body>.*?)^```", re.S | re.M)
changed = 0
for md in sorted((root / "wiki").rglob("*.md")):
    text = md.read_text(encoding="utf-8")
    def sub(m):
        global changed
        src = (root / m["src"]).read_text(encoding="utf-8")
        new = "\n".join(W._normalize_code(W.extract_region(src, m["reg"]))) + "\n"
        if new != m["body"]:
            changed += 1
            print("sync", md.relative_to(root), m["src"] + "#" + m["reg"])
        return "```" + m["info"] + "\n" + new + "```"
    out = FENCE.sub(sub, text)
    if out != text:
        md.write_text(out, encoding="utf-8", newline="\n")
print("changed blocks:", changed)
