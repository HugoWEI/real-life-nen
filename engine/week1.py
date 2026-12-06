"""Writes the first week of post specs to engine/posts/. Edit the lines here, then run generate.py."""
import json, pathlib

T = ["Abstract", "Spatial", "Pragmatic", "Artistic", "Dexterity", "Inner", "Social", "Verbal"]
TAGS = "#aura #personalitytest #personality #auratype #fyp"


def listicle(pid, hook, sub, lines, label, caption, cta=None):
    slides = [{"kind": "hook", "text": hook, "sub": sub}]
    slides += [{"kind": "type", "type": t, "text": lines[t], "label": label} for t in T]
    slides.append({"kind": "cta", **(cta or {})})
    return {"id": pid, "caption": f"{caption} {TAGS}", "slides": slides}


POSTS = [
    listicle("d1-born-with", "Everyone is born with 1 of 8 aura types.", "You can train the others. Your native one is the only one that goes to 100%.",
             {"Abstract": "You understand the theory before the example.",
              "Spatial": "You never get lost. Ever.",
              "Pragmatic": "You finish things. Everyone else just starts them.",
              "Artistic": "You know a room is wrong the second you walk in.",
              "Dexterity": "Your hands learn faster than your brain.",
              "Inner": "Everyone panics. You get calmer.",
              "Social": "You read the room before anyone speaks.",
              "Verbal": "You win arguments you should have lost."},
             "you're this if", "Which one were you born with? Comment your type 👇"),
    listicle("d2-3am", "Each aura type at 3am", None,
             {"Abstract": "Proving something nobody asked about.",
              "Spatial": "Rearranging furniture in their head.",
              "Pragmatic": "Making a to-do list for the to-do list.",
              "Artistic": "Changing their whole aesthetic.",
              "Dexterity": "Fixing something that wasn't broken.",
              "Inner": "Asleep. Discipline.",
              "Social": "Texting 4 people at once.",
              "Verbal": "Writing a paragraph they will never send."},
             "at 3am", "Be honest, which one is you? 😭"),
    listicle("d3-red-flags", "Red flags of each aura type 🚩", None,
             {"Abstract": "Says 'technically' before every sentence.",
              "Spatial": "Corrects your directions while you drive.",
              "Pragmatic": "Turns your date into a project plan.",
              "Artistic": "Judged your outfit before saying hi.",
              "Dexterity": "Fixes your stuff without asking.",
              "Inner": "Left on read. For your own good.",
              "Social": "Knows your friends better than you do.",
              "Verbal": "Wins the fight. Loses the relationship."},
             "red flag", "Tag someone with the worst red flag 🚩"),
    {"id": "d4-opposites", "caption": f"In this town your opposite type caps at 40%. Forever. Which pair are you stuck in? {TAGS}",
     "slides": [{"kind": "hook", "text": "In this town, your opposite aura type caps at 40%. Forever.", "sub": "Here's who can never become who."},
                {"kind": "pair", "a": "Abstract", "b": "Dexterity", "text": "Can derive the physics of parallel parking. Cannot parallel park."},
                {"kind": "pair", "a": "Spatial", "b": "Inner", "text": "Can design the perfect plan. Cannot follow it for one week."},
                {"kind": "pair", "a": "Pragmatic", "b": "Social", "text": "Gets everything done. Nobody wants to do it with them."},
                {"kind": "pair", "a": "Artistic", "b": "Verbal", "text": "Knows it looks amazing. Cannot explain why."},
                {"kind": "cta", "text": "Find out which side you're on."}]},
    listicle("d5-group-project", "Each aura type in a group project", None,
             {"Abstract": "Redesigns the whole framework on the last day.",
              "Spatial": "Makes the diagram. Disappears.",
              "Pragmatic": "Does 80% of the work. Mentions it once a day.",
              "Artistic": "Only cares about the slides' font.",
              "Dexterity": "Builds the actual prototype in one night.",
              "Inner": "Calmly submits it at 23:59.",
              "Social": "Never worked. Somehow got the best grade.",
              "Verbal": "Presents it like they built it."},
             "in a group project", "Which one was in your group 💀"),
    listicle("d6-wifi-dies", "When the wifi dies, each aura type…", None,
             {"Abstract": "Starts explaining how routers work.",
              "Spatial": "Already found the best signal spot.",
              "Pragmatic": "Hotspot on in 4 seconds.",
              "Artistic": "Finally picks up the guitar.",
              "Dexterity": "Opens the router. Fixes it. Somehow.",
              "Inner": "Didn't notice. Was meditating.",
              "Social": "Goes to the neighbours. Comes back with friends.",
              "Verbal": "Writes a strongly worded email to the provider."},
             "when the wifi dies", "Which one are you when the wifi dies? 📶"),
    listicle("d7-toxic-trait", "The toxic trait of each aura type", None,
             {"Abstract": "Thinks being right is a personality.",
              "Spatial": "Can't let you load the dishwasher wrong.",
              "Pragmatic": "Treats feelings like a bug to fix.",
              "Artistic": "Won't eat at a restaurant with bad lighting.",
              "Dexterity": "'I'll just do it myself.' Every time.",
              "Inner": "Will never tell you they're upset.",
              "Social": "Agrees with everyone. Means it with no one.",
              "Verbal": "Has a comeback ready 3 days later."},
             "toxic trait", "Drop your type and your toxic trait 👇"),
]

out = pathlib.Path(__file__).resolve().parent / "posts"
out.mkdir(exist_ok=True)
for p in POSTS:
    p["slides"] = [{k: v for k, v in s.items() if v is not None} for s in p["slides"]]
    (out / f"{p['id']}.json").write_text(json.dumps(p, ensure_ascii=False, indent=1), encoding="utf-8")
print(len(POSTS), "posts written")
