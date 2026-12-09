"""Add motors and servos to a VRS robotfile.urdf that has none, so the robot drives in the VRS importer.

  python vrs_motors.py <robot folder> [--force]
  (or: blender --background --python vrs_motors.py -- <robot folder> [--force])

  * wheel joints        -> drive motors frontLeft #0, backLeft #1, frontRight #2, backRight #3
                           (right side powered "- 1"); other motors get #4..#6 (7 at most)
  * wheel elements with an empty type get type="2:0" offset="+/0"
  * prismatic joints    -> one "lift" motor per connected slide chain (all stages powered together)
  * free revolute       -> a motor named after the joint's child link
  * limited revolute    -> a servo
Writes robotfile.urdf in place after saving robotfile.urdf.bak. A URDF that already has motors is left alone
unless --force.
"""
import sys, os, shutil, xml.etree.ElementTree as ET

a = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
folder = a[0]; force = "--force" in a
path = os.path.join(folder, "robotfile.urdf")
tree = ET.parse(path); root = tree.getroot()
if (root.findall("motor") or root.findall("servo")) and not force:
    sys.exit("already has motors: " + path)
for m in root.findall("motor") + root.findall("servo"): root.remove(m)

J = []
for j in root.findall("joint"):
    lim = j.find("limit")
    J.append(dict(name=j.get("name"), type=j.get("type"), parent=j.find("parent").get("link"), child=j.find("child").get("link"),
                  origin=[float(x) for x in j.find("origin").get("xyz").split()], wheel=j.find("wheel") is not None,
                  limited=lim is not None and (lim.get("lower") or "") != "" and (lim.get("upper") or "") != ""))
# A wheel element with an empty type breaks the importer; default to mecanum.
for w in root.iter("wheel"):
    if not (w.get("type") or "").strip(): w.set("type", "2:0")
    if not (w.get("offset") or "").strip(): w.set("offset", "+/0")
cm = sorted(f for f in os.listdir(folder) if f.lower().endswith(".stl") and "cm" in os.path.splitext(f)[0].split("unitycomp_")[-1])
if cm: print("WARNING: leave these colour meshes out of a web-importer upload (they crash parseURDF):", ", ".join(cm))

# Drive motors: the game drives index 0 = front-left, 1 = back-left, 2 = front-right, 3 = back-right,
# and right-side wheels are powered "- 1" or the two sides fight. VRS frame: front +Z, left +X.
DRIVE_SLOT = {"frontLeft": 0, "backLeft": 1, "frontRight": 2, "backRight": 3}
MAX_MOTORS = 7  # BioBuzz has drive slots for motor index 0..6
out, drive = [], []
wheels = [j for j in J if j["wheel"]]
if wheels:
    cx = sum(j["origin"][0] for j in wheels) / len(wheels); cz = sum(j["origin"][2] for j in wheels) / len(wheels)
    for j in wheels:
        nm = ("front" if j["origin"][2] > cz else "back") + ("Left" if j["origin"][0] > cx else "Right")
        if any(d[1] == nm for d in drive): print("WARNING: two wheels at %s; %s gets no motor" % (nm, j["name"])); continue
        drive.append(("motor", nm, [j["name"]], DRIVE_SLOT[nm], "-" if nm.endswith("Right") else "+"))
drive.sort(key=lambda d: d[3])
# prismatic chains: joints sharing links belong together
pris = [j for j in J if j["type"] == "prismatic"]
groups = []
for j in pris:
    hit = [g for g in groups if any({j["parent"], j["child"]} & {k["parent"], k["child"]} for k in g)]
    merged = [j] + [k for g in hit for k in g]
    groups = [g for g in groups if g not in hit] + [merged]
for i, g in enumerate(groups):
    out.append(("motor", "lift" if len(groups) == 1 else "lift %d" % (i + 1), [k["name"] for k in sorted(g, key=lambda k: k["name"])]))
for j in J:
    if j["wheel"] or j["type"] != "revolute": continue
    out.append(("servo" if j["limited"] else "motor", "%s %s" % ("servo" if j["limited"] else "motor", j["child"]), [j["name"]]))

mi, si, rows = 4, 0, []  # non-drive motors start at index 4
for kind, nm, js, *slot in drive + [o + (None, "+") for o in out]:
    idx, sign = slot
    pw = ",".join("%s %s 1" % (n, sign) for n in js)
    if kind == "motor":
        if idx is None:
            if mi >= MAX_MOTORS: print("WARNING: no motor slot left for %s; max %d motors" % (nm, MAX_MOTORS)); continue
            idx = mi; mi += 1
        # ratio must be a plain integer: the importer reads it with int.TryParse ("20:1" fails)
        e = ET.SubElement(root, "motor", name=nm, index=str(idx), brand="3", ratio="20")
        ET.SubElement(e, "override", rpm="300", torque="297.4", encoder="560")
    else:
        e = ET.SubElement(root, "servo", name=nm, index=str(si), brand="0", ratio="0", continuous="false"); si += 1
        ET.SubElement(e, "override", rpm="0.5", torque="13.5")
    ET.SubElement(e, "powered", joints=pw)
    rows.append("%-6s %-22s %s %s" % (kind, nm, "#%d" % idx if kind == "motor" else "", pw))
shutil.copyfile(path, path + ".bak")
tree.write(path, xml_declaration=True, encoding="unicode")
print("\n".join(rows))
