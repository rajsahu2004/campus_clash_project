"""Generate social_pool.csv: a synthetic library of Australian social posts about AI.
collect_social.py searches this pool with topic keywords, standing in for the
Reddit / X APIs. All posts are invented (source = synthetic)."""
import hashlib, random
from datetime import datetime, timedelta, timezone
import pandas as pd

random.seed(2026)
PLACES = {  # region -> state
    "Perth": "Western Australia", "Joondalup": "Western Australia", "Fremantle": "Western Australia",
    "Bunbury": "Western Australia", "Geraldton": "Western Australia", "Albany": "Western Australia",
    "Kalgoorlie": "Western Australia", "Karratha": "Western Australia", "Port Hedland": "Western Australia",
    "Newman": "Western Australia", "Broome": "Western Australia", "Mandurah": "Western Australia",
    "Sydney": "New South Wales", "Newcastle": "New South Wales", "Parramatta": "New South Wales",
    "Melbourne": "Victoria", "Geelong": "Victoria", "Ballarat": "Victoria",
    "Brisbane": "Queensland", "Gold Coast": "Queensland", "Townsville": "Queensland",
    "Adelaide": "South Australia", "Hobart": "Tasmania", "Darwin": "Northern Territory", "Canberra": "Australian Capital Territory",
}
WA = [p for p, s in PLACES.items() if s == "Western Australia"]
OTHER = [p for p, s in PLACES.items() if s != "Western Australia"]
SUBS = {"Western Australia": ["perth", "westernaustralia"], "New South Wales": ["sydney", "australia"], "Victoria": ["melbourne", "australia"],
        "Queensland": ["brisbane", "australia"], "South Australia": ["Adelaide"], "Tasmania": ["tasmania"],
        "Northern Territory": ["darwin"], "Australian Capital Territory": ["canberra"]}

# theme: (statements, places that fit or None for any)
THEMES = {
 "health_triage": (["AI triage at the {p} hospital emergency department cut wait times, but patients still want a nurse to talk to",
   "Our GP clinic in {p} now uses an AI intake chatbot before you see a doctor",
   "Health workers in {p} worry AI triage tools are arriving before more nurses do",
   "The AI triage trial in {p} needs clear clinical accountability when it gets a case wrong",
   "My mum waited less in ED in {p} after the AI triage system went in. Credit where it's due",
   "Patient data from {p} clinics feeding AI triage models should stay onshore"], None),
 "health_imaging": (["Radiology AI flagged something on my scan in {p} that the first read missed",
   "Radiologists in {p} say AI imaging tools help, but false positives scare patients",
   "Hospitals in {p} should publish error rates for their AI medical imaging before expanding it",
   "AI reading X-rays and CT scans in {p} is useful if a radiologist still signs off",
   "Cancer screening with AI imaging in {p} could cut waiting lists if it's properly tested"], None),
 "mining": (["Another autonomous haulage expansion near {p}. Fewer FIFO driving jobs again",
   "Autonomous trucks at mine sites near {p} are safer, but local apprentices need training on the new gear",
   "Mining automation around {p} means fewer workers flying in and less spending in town",
   "Remote operations centres for the mines are in Perth, not {p}. Locals lose out",
   "My brother went from driving haul trucks near {p} to a remote operations role and earns more now",
   "Driverless trucks and drills at the mine near {p}. Productivity is up, but who shares the gains?"], ["Karratha", "Port Hedland", "Newman", "Kalgoorlie", "Perth", "Broome", "Geraldton"]),
 "tech_jobs": (["Using Copilot every day at work in {p}. Productivity is up but junior developer hiring has frozen",
   "Applied to 40 junior software developer roles in {p}. Half want AI skills and none want to train juniors",
   "AI coding assistants in {p} tech teams speed delivery, but technical debt shows up later",
   "Our team in {p} banned blind AI-generated code merges after a production bug",
   "Software engineers in {p} who learn AI tools well are getting promoted faster"], None),
 "universities": (["Students at {p} universities are handing in ChatGPT essays and markers can't tell",
   "Uni assessment in {p} is moving to oral exams because of generative AI",
   "Lecturers in {p} need clear rules on generative AI in assignments, not every course making its own",
   "Banning ChatGPT in university exams in {p} is pointless. Teach students how to check its work",
   "Generative AI helped me understand my university statistics course in {p} better than the lectures"], None),
 "schools": (["Kids at {p} primary schools are using AI tutors for homework. Helpful, but are they learning the basics?",
   "Teachers in {p} schools want state guidance on AI in classrooms, not more improvising",
   "AI literacy should be in the school curriculum in {p}, with proper teacher training",
   "Year 9s in {p} pasting AI answers into homework without reading them",
   "Regional schools near {p} need the same access to AI tools as city private schools"], None),
 "datacentres": (["Another AI data centre proposed near {p}. Who pays for the water and power?",
   "AI data centres near {p} should only go ahead if renewables keep pace with demand",
   "Electricity prices are already high in {p}. Now AI data centres want more of the grid",
   "A data centre near {p} means construction jobs, but publish the water use first",
   "Hyperscale AI computing sites near {p} need independent environmental review"], None),
 "privacy": (["Facial recognition cameras in {p} shopping centres are a privacy problem, not a product feature",
   "Where do AI chatbot prompts from {p} users get stored? The Privacy Act needs to catch up",
   "Council in {p} wants AI CCTV analytics in the city. I want a public privacy assessment first",
   "Smart cameras in {p} nightlife precincts are surveillance with extra steps",
   "My personal data shouldn't be used to train AI models without consent, whether I'm in {p} or anywhere"], None),
 "callcentres": (["The call centre in {p} replaced night shifts with an AI voice agent and customers are furious",
   "AI phone bots in {p} keep looping people who need hardship support",
   "Telco AI customer support in {p} is fine for password resets, useless for billing disputes",
   "Customer service jobs in {p} are being cut for AI chatbots. Where do those workers go?",
   "AI agents in {p} contact centres need a human handover for complex cases"], None),
 "policy": (["WA needs its own AI policy that says what we want AI to deliver, not just rules about risk",
   "State government AI regulation matters more than Canberra speeches for clinics, mines and schools in {p}",
   "Government agencies in {p} are buying AI tools without clear procurement rules",
   "We need a public register of where government uses AI to make decisions about people in {p}",
   "AI regulation should protect people without crushing small businesses in {p}"], None),
 "admin_jobs": (["Entry-level admin jobs in {p} are disappearing and AI is part of the reason",
   "Graduate jobs in {p} now expect AI skills from day one with no training",
   "My data entry job in {p} got automated. TAFE short courses on AI helped me retrain",
   "AI is taking the boring parts of office work in {p} and I'm doing more interesting tasks now",
   "Interest rates are hurting hiring in {p} as much as AI is. It's not one cause"], None),
 "misinformation": (["Saw an AI deepfake of a local politician in {p} shared on Facebook. Scary how real it looked",
   "AI-generated fake news about {p} spread faster than the correction",
   "Scam calls using AI voice cloning are hitting older people in {p}",
   "Elections need rules on AI deepfakes before the next campaign reaches {p}"], None),
 "agriculture": (["Farmers near {p} are using AI drones to check crops and water use",
   "AI weather and yield prediction is helping growers near {p}, if the internet works out there",
   "Regional connectivity near {p} is too poor for the AI farm tools everyone keeps promoting"], ["Geraldton", "Albany", "Bunbury", "Kalgoorlie", "Ballarat", "Townsville", "Darwin"]),
}
REACT = {"pos": ["Honestly a good change.", "Cautiously optimistic.", "This is working better than I expected.", "Good to see."],
         "neg": ["Not happy about this.", "Nobody asked us.", "This will go badly.", "Feels rushed."],
         "neu": ["Curious how this plays out.", "Depends on the details.", "Anyone else seeing this?", ""]}

END = datetime(2026, 12, 5, 18, 0, tzinfo=timezone(timedelta(hours=8)))
rows, seen = [], set()
target = 500
while len(rows) < target:
    theme = random.choice(list(THEMES))
    stmts, fit = THEMES[theme]
    pool_places = fit or (WA if random.random() < 0.5 else OTHER)
    p = random.choice(pool_places)
    base = random.choice(stmts)
    if "{p}" not in base and PLACES[p] != "Western Australia":
        continue
    text = base.format(p=p) + ". " + random.choice(REACT[random.choice(["pos", "neg", "neu", "neg"])])
    text = text.replace("?.", "?").replace("..", ".").strip()
    if text in seen:
        continue
    seen.add(text)
    state = PLACES[p]
    platform = random.choice(["Reddit", "X"])
    n = len(rows) + 1
    t = END - timedelta(days=random.randint(0, 55), hours=random.randint(0, 23), minutes=random.randint(0, 59))
    if platform == "Reddit":
        sub = random.choice(SUBS[state])
        url = f"https://www.reddit.com/r/{sub}/comments/sp{n:04d}/"
        pid = f"rd_sp{n:04d}"
    else:
        sid = 1905000000000000000 + n
        url = f"https://x.com/user/status/{sid}"
        pid = f"x_{sid}"
    rows.append(dict(post_id=pid, url=url, platform=platform,
                     name="user_" + hashlib.sha256(f"demo{n}".encode()).hexdigest()[:8],
                     text=text, region=p, state=state,
                     timestamp=t.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
                     source="synthetic", _theme=theme))
df = pd.DataFrame(rows).sort_values("timestamp")
df.drop(columns="_theme").to_csv("social_pool.csv", index=False)
print(len(df), "posts;", (df.state == "Western Australia").mean().round(2), "WA share")
print(df._theme.value_counts().to_string())
