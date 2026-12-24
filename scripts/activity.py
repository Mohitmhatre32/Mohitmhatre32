"""Keep the profile details inside the summary card's left column."""
from pathlib import Path
from urllib.request import urlopen
import xml.etree.ElementTree as ET

URL = ("https://github-profile-summary-cards.vercel.app/api/cards/profile-details"
       "?username=Mohitmhatre32&theme=github_dark&name=Mohit%20Mhatre")
NS = "http://www.w3.org/2000/svg"
ET.register_namespace("", NS)


def format_card(data):
    root = ET.fromstring(data)
    if root.tag != f"{{{NS}}}svg" or root.get("viewBox") != "0 0 700 200":
        raise ValueError("Unexpected summary card layout")
    if not any(len(p.get("d", "")) > 100 and p.get("stroke") == "#40c463"
               for p in root.iter(f"{{{NS}}}path")):
        raise ValueError("Missing activity curve")
    for label in root.iter(f"{{{NS}}}text"):
        if label.get("x") == "21" and label.get("y") == "98":
            if (label.text or "").strip() == "Dwarkadas J Sanghvi College Of Engineering":
                label.text = "DJSCE"
            elif len(label.text or "") > 24:
                raise ValueError("Review new profile label before publishing")
    return ET.tostring(root, encoding="utf-8") + b"\n"


if __name__ == "__main__":
    with urlopen(URL, timeout=30) as response:
        Path("assets/activity.svg").write_bytes(format_card(response.read()))
