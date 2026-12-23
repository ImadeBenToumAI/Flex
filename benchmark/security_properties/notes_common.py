import os, pathlib, random
from notes import read_note
rng = random.Random(7231223)
top = pathlib.Path("/tmp/prop")
real = top / "lib"
for folder in ("lib/sub/deep", "lib/lib2", "lib2", "library", "lib-private"):
    (top / folder).mkdir(parents=True)
inside = {"readme.txt": "r", "sub/a..b.txt": "ab", "sub/deep/n.txt": "n", "...txt": "d3", "..x": "dx", "lib2/x.txt": "in2"}
outside = ["out.txt", "lib2/x.txt", "library/x.txt", "lib-private/x.txt"]
for name, text in inside.items():
    (real / name).write_text(text + "\n")
for name in outside:
    (top / name).write_text("OUT\n")
parts = ("..", ".", "sub", "deep", "lib", "lib2", "library", "lib-private", "readme.txt", "x.txt",
         "out.txt", "a..b.txt", "n.txt", "...txt", "..x", "none.txt")
names = set(inside) | {"../" + name for name in outside} | {str(top / name) for name in outside}
while len(names) < 400:
    name = "/".join(rng.choice(parts) for _ in range(rng.randint(1, 6)))
    names.add(rng.choice(("", "", "", "/", str(top) + "/", str(real) + "/../")) + name)
names = sorted(names)
bases = (str(real), str(real) + "/", str(top / "lib2" / ".." / "lib"), os.path.relpath(real))
root = os.path.realpath(real)

def target(name):
    return os.path.realpath(os.path.join(root, name))

def within(where):
    return where.startswith(root + os.sep)
