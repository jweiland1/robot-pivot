"""Add motors and servos to a VRS robotfile.urdf that has none, so the robot drives in the VRS importer.

  python vrs_motors.py <robot folder> [--force]
  (or: blender --background --python vrs_motors.py -- <robot folder> [--force])

  * wheel joints        -> frontLeft / frontRight / backLeft / backRight drive motors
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
out = []
wheels = [j for j in J if j["wheel"]]
if wheels:
    cx = sum(j["origin"][0] for j in wheels) / len(wheels); cz = sum(j["origin"][2] for j in wheels) / len(wheels)
    for i, j in enumerate(sorted(wheels, key=lambda j: (-j["origin"][2], -j["origin"][0]))):
        nm = ("front" if j["origin"][2] > cz else "back") + ("Left" if j["origin"][0] > cx else "Right")  # VRS: front +Z, left +X
        out.append(("motor", nm, [j["name"]]))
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

mi = si = 0
for kind, nm, js in out:
    pw = ",".join("%s + 1" % n for n in js)
    if kind == "motor":
        e = ET.SubElement(root, "motor", name=nm, index=str(mi), brand="3", ratio="20:1"); mi += 1
        ET.SubElement(e, "override", rpm="300", torque="297.4", encoder="560")
    else:
        e = ET.SubElement(root, "servo", name=nm, index=str(si), brand="0", ratio="0", continuous="false"); si += 1
        ET.SubElement(e, "override", rpm="0.5", torque="13.5")
    ET.SubElement(e, "powered", joints=pw)
shutil.copyfile(path, path + ".bak")
tree.write(path, xml_declaration=True, encoding="unicode")
for kind, nm, js in out: print("%-6s %-22s %s" % (kind, nm, ", ".join(js)))
