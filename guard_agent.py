from pathlib import Path

p = Path("agent.py")
lines = p.read_text(encoding="utf-8").splitlines(keepends=True)

start_idx = None
for i, line in enumerate(lines):
    if "while True:" in line or ("Чи:" in line and "input" in line):
        start_idx = i
        break

if start_idx is None:
    raise SystemExit("CLI loop олдсонгүй")

prev = "".join(lines[max(0, start_idx - 4):start_idx])
if "__name__" not in prev:
    guarded = ['\nif __name__ == "__main__":\n']
    for line in lines[start_idx:]:
        guarded.append("    " + line if line.strip() else line)
    p.write_text("".join(lines[:start_idx]) + "".join(guarded), encoding="utf-8")
    print(f"OK: {start_idx + 1}-р мөрөөс хойш хамгааллаа.")
else:
    print("Аль хэдийн хамгаалагдсан байна.")
