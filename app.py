"""
Election Process Assistant - Powered by Google Gemini AI
Falls back to rich built-in responses when API quota is unavailable.
Python 3.14+ compatible | Deployable on Google Cloud Run
"""

import os
import time
import logging
from flask import Flask, render_template, request, jsonify

# ── BOM-safe .env loader ──────────────────────────────────────────────────────
def load_env_file():
    env_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), ".env")
    if not os.path.exists(env_path):
        return
    with open(env_path, "rb") as f:
        raw = f.read()
    if raw.startswith(b"\xef\xbb\xbf"):
        raw = raw[3:]
    for line in raw.decode("utf-8", errors="ignore").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, _, value = line.partition("=")
        key   = key.strip()
        value = value.strip().strip('"').strip("'")
        if key and value and key not in os.environ:
            os.environ[key] = value

load_env_file()

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = Flask(__name__)

# ── Gemini setup ──────────────────────────────────────────────────────────────
GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY", "").strip()
MODELS = ["gemini-2.0-flash", "gemini-2.0-flash-lite", "gemini-1.5-pro"]

client = None
if GEMINI_API_KEY:
    try:
        from google import genai
        client = genai.Client(api_key=GEMINI_API_KEY)
        logger.info("GEMINI_API_KEY loaded: %s... | Gemini client initialised OK", GEMINI_API_KEY[:8])
    except Exception as exc:
        logger.error("Gemini init failed: %s", exc)
else:
    logger.warning("GEMINI_API_KEY not set — using built-in smart responses")

SYSTEM_PROMPT = (
    "You are CivicGuide, an expert, friendly, and impartial assistant "
    "explaining election processes, timelines, and civic participation. "
    "Stay non-partisan and factual. Default to US elections. "
    "Keep responses 150-300 words. End with a follow-up question."
)

# ── Election Data ─────────────────────────────────────────────────────────────
ELECTION_TIMELINE = [
    {"phase":"Voter Registration","icon":"📝","months_before":"Up to 30 days before election",
     "description":"Citizens register to vote with local election authorities",
     "steps":["Check eligibility (age, citizenship, residency)","Gather required documents (ID, proof of address)","Register online, by mail, or in person","Verify registration status","Update registration if you move"]},
    {"phase":"Candidate Filing","icon":"📋","months_before":"6-12 months before election",
     "description":"Candidates officially declare their intent to run for office",
     "steps":["Meet eligibility requirements for the office","File declaration of candidacy","Pay filing fees or collect petition signatures","Form a campaign committee","Register with election commission"]},
    {"phase":"Primary Elections","icon":"🗳️","months_before":"3-6 months before general election",
     "description":"Party members select their nominees for the general election",
     "steps":["Candidates campaign within their party","Registered party members vote","Winners advance as party nominees","Delegates selected for party conventions","Party platforms finalized"]},
    {"phase":"General Election Campaign","icon":"📣","months_before":"1-3 months before election day",
     "description":"Nominees from all parties campaign for votes",
     "steps":["Campaign rallies and town halls","Candidate debates","Advertising and outreach","Voter education and get-out-the-vote efforts","Final canvassing and mobilization"]},
    {"phase":"Election Day","icon":"🏛️","months_before":"Election Day",
     "description":"Citizens cast their votes at polling locations",
     "steps":["Polls open (typically 6am-8pm local time)","Voters check in and receive ballots","Votes cast (in-person, absentee, or mail-in)","Polls close and counting begins","Initial results reported"]},
    {"phase":"Vote Counting & Certification","icon":"🔢","months_before":"Days to weeks after election",
     "description":"All ballots are counted, verified, and results certified",
     "steps":["All ballots (including mail-in) counted","Provisional ballots reviewed","Canvassing boards verify results","Recounts if margins are close","Official results certified by state authorities"]},
    {"phase":"Transition & Inauguration","icon":"🎗️","months_before":"Weeks to months after certification",
     "description":"Winners prepare to take office and are formally sworn in",
     "steps":["Electoral College votes (presidential elections)","Congress certifies Electoral College results","Transition period begins","Inauguration ceremony","New officials assume their duties"]},
]

QUICK_TOPICS = [
    {"label":"How to Register to Vote",    "query":"How do I register to vote? What are the steps and requirements?"},
    {"label":"Election Day Guide",         "query":"What happens on Election Day? Walk me through the entire voting process step by step."},
    {"label":"Primary vs General Election","query":"What is the difference between a primary election and a general election?"},
    {"label":"Electoral College Explained","query":"Can you explain how the Electoral College works in simple terms?"},
    {"label":"How Votes Are Counted",      "query":"How are votes counted after an election? What is the certification process?"},
    {"label":"Absentee & Mail-in Voting",  "query":"How does absentee or mail-in voting work? What are the steps?"},
    {"label":"Who Can Run for Office?",    "query":"What are the requirements to run for political office in the US?"},
    {"label":"How Are Winners Decided?",   "query":"How are election winners determined? Explain majority, plurality, and runoffs."},
]

# ── Routes ────────────────────────────────────────────────────────────────────
@app.route("/")
def index():
    return render_template("index.html")

@app.route("/api/timeline")
def get_timeline():
    return jsonify({"timeline": ELECTION_TIMELINE})

@app.route("/api/topics")
def get_topics():
    return jsonify({"topics": QUICK_TOPICS})

@app.route("/api/chat", methods=["POST"])
def chat():
    try:
        data = request.get_json()
        if not data or "message" not in data:
            return jsonify({"error": "No message provided"}), 400
        user_message = data["message"].strip()
        history      = data.get("history", [])
        if not user_message:
            return jsonify({"error": "Empty message"}), 400

        # Try Gemini API
        if client:
            result = try_gemini(user_message, history)
            if result:
                return jsonify({"response": result})

        # Smart built-in fallback (always works)
        return jsonify({"response": smart_response(user_message), "builtin": True})

    except Exception as exc:
        logger.error("Chat error: %s", exc)
        return jsonify({"response": smart_response(data.get("message","")),"builtin": True})

def try_gemini(user_message, history):
    """Try Gemini API, return None if quota/error."""
    try:
        from google.genai import types
        contents = []
        for msg in history[-6:]:
            role = "user" if msg.get("role") == "user" else "model"
            contents.append(types.Content(role=role, parts=[types.Part(text=msg["content"])]))
        contents.append(types.Content(role="user", parts=[types.Part(text=user_message)]))
        cfg = types.GenerateContentConfig(system_instruction=SYSTEM_PROMPT, temperature=0.7, max_output_tokens=1024)
        for model_name in MODELS:
            try:
                resp = client.models.generate_content(model=model_name, contents=contents, config=cfg)
                logger.info("Gemini response from %s", model_name)
                return resp.text
            except Exception as exc:
                err = str(exc)
                if any(x in err for x in ["429","RESOURCE_EXHAUSTED","404","NOT_FOUND"]):
                    logger.warning("Skipping %s: %s", model_name, err[:60])
                    time.sleep(0.5)
                    continue
                raise
    except Exception as exc:
        logger.warning("Gemini unavailable: %s", str(exc)[:80])
    return None

@app.route("/api/health")
def health():
    return jsonify({"status":"healthy","ai_enabled": client is not None})

# ── Smart Built-in Responses (rich, keyword-matched) ─────────────────────────
RESPONSES = {
    "register|registration|sign up|enroll": """**How to Register to Vote** 📝

Voter registration is your first step to participating in democracy. Here's the complete process:

✅ **Step 1 — Check Eligibility**
- Must be a US citizen (natural-born or naturalized)
- Must be at least 18 years old on or before Election Day
- Must be a resident of the state where you're registering
- Must not be currently serving a felony sentence (varies by state)

✅ **Step 2 — Gather Your Documents**
- Government-issued photo ID (driver's license or passport)
- Social Security Number (last 4 digits in most states)
- Current proof of address (utility bill, bank statement)

✅ **Step 3 — Choose How to Register**
- **Online:** Visit vote.gov — fastest method, available in most states
- **By Mail:** Download your state's form, complete it, and mail it in
- **In Person:** Visit your local election office, DMV, or library
- **Same-Day Registration:** Available in 21 states on Election Day

✅ **Step 4 — Confirm Your Registration**
- You'll receive a voter registration card by mail
- Check your status anytime at vote.gov
- Update your registration if you move to a new address

⚠️ **Key Deadlines:** Most states require registration 15–30 days before Election Day. Some states allow same-day registration.

Would you like to know what to bring on Election Day, or how to find your polling place?""",

    "election day|polling|vote|booth|ballot|cast": """**Your Complete Election Day Guide** 🏛️

Here's everything that happens on Election Day, step by step:

**Before You Go**
✅ Find your polling place at vote.gov (enter your address)
✅ Check your state's ID requirements
✅ Review your sample ballot in advance
✅ Polls are typically open from **6:00 AM to 8:00 PM** local time

**At the Polling Place**
✅ Check in at the registration table — give your name and address
✅ Show your ID if required in your state
✅ Receive your official ballot
✅ Go to a private voting booth

**Casting Your Vote**
✅ Mark your choices carefully — follow all instructions
✅ For paper ballots: fill in the oval completely
✅ For electronic machines: make selections on the touchscreen
✅ Review your choices before submitting
✅ Feed your ballot into the scanner or press "Submit"
✅ Receive your **"I Voted"** sticker! 🗳️

**If You Have Problems**
- If your name isn't on the roll → request a **provisional ballot** (your right by law)
- If you make a mistake → ask for a new ballot before submitting
- If you need help → poll workers must assist you

**After Voting**
Results begin coming in as polls close. Final certified results may take days to weeks.

Would you like to know how votes are counted after polls close?""",

    "primary|caucus|nominee|nomination": """**Primary Elections Explained** 🗳️

A primary election is how political parties choose their candidate (nominee) before the general election.

**Types of Primaries**

📋 **Closed Primary**
- Only registered members of that party can vote
- Example: Only registered Democrats vote in the Democratic primary
- Used in: New York, Pennsylvania, Florida

📋 **Open Primary**
- Any registered voter can participate, regardless of party
- You choose which party's ballot to vote on that day
- Used in: Michigan, Wisconsin, Texas

📋 **Blanket/Jungle Primary**
- All candidates appear on one ballot
- Top 2 vote-getters advance, regardless of party
- Used in: California, Louisiana

**The Timeline**
1. Candidates announce their campaigns (12-18 months before Election Day)
2. Primary debates and campaigning (6-12 months before)
3. Primaries/caucuses held state by state (Feb-June of election year)
4. Party conventions — nominee officially selected (summer)
5. General election campaign begins

**Caucuses vs. Primaries**
- **Primary:** Secret ballot, like a regular election
- **Caucus:** Public gathering where voters stand in groups for their candidate (Iowa uses this)

Would you like me to explain how the general election works after primaries are done?""",

    "electoral college|270|electors|electoral vote": """**The Electoral College Explained** 🎓

The Electoral College is the system used to elect the US President — not a direct popular vote.

**How It Works**

✅ **Step 1 — Each state gets electors**
- Number = Senators (2) + House Representatives (varies by population)
- California: 54 electors | Wyoming: 3 electors
- Total: **538 electors** nationwide

✅ **Step 2 — Winner-Takes-All (in most states)**
- Whichever candidate wins the popular vote in a state gets ALL of that state's electors
- Maine and Nebraska split their electors proportionally

✅ **Step 3 — 270 to win**
- A candidate needs **270 electoral votes** to win the presidency
- This is a majority of 538

✅ **Step 4 — Electors cast their votes**
- December after the election, electors meet in their state capitals
- They formally cast their electoral votes

✅ **Step 5 — Congress certifies**
- In January, Congress counts and certifies the electoral votes
- The winner is officially declared President-elect

**Why does it exist?**
The founders created it in 1787 as a compromise between election by Congress and a direct popular vote. It gives smaller states more relative influence.

**Controversy:** A candidate can win the presidency while losing the national popular vote (happened in 2000 and 2016).

Would you like to know how votes are counted and certified after Election Day?""",

    "count|counting|certif|tally|result": """**How Votes Are Counted & Certified** 🔢

Vote counting is a multi-layered process designed to ensure accuracy and integrity.

**On Election Night**
✅ Polls close → counting begins immediately
✅ Electronic machines tabulate in-person votes first
✅ Partial results reported throughout the night
✅ These are UNOFFICIAL results

**After Election Night**
✅ **Mail-in & Absentee Ballots** — processed (may take days)
✅ **Provisional Ballots** — reviewed individually (voters whose eligibility needs verification)
✅ **Overseas & Military Ballots** — counted last (deadline extends after Election Day)

**The Official Canvass (1-3 weeks after election)**
✅ County election boards review all ballots
✅ Verify signatures on mail-in ballots
✅ Reconcile machine counts with paper records
✅ Resolve any discrepancies

**Recounts**
- Triggered automatically if margin is under 0.5% (varies by state)
- Either candidate can request a recount (usually must pay a fee)
- Can be done by hand or machine

**Certification Timeline**
✅ County certifies results → State certifies results
✅ Governor signs Certificate of Ascertainment
✅ For President: Electoral College meets in December
✅ Congress certifies Electoral College results in January

**What ensures accuracy?**
Bipartisan observers, paper audit trails, logic & accuracy testing, and post-election audits.

Would you like to know how the transition to a new administration works after certification?""",

    "absentee|mail.in|mail in|postal|vote by mail": """**Absentee & Mail-in Voting Guide** ✉️

Mail-in voting allows you to cast your ballot without going to a polling place.

**Two Types**

📋 **Absentee Voting** (traditional)
- Must provide a valid reason (travel, illness, disability, military service)
- Available in all 50 states

📋 **No-Excuse Mail-in Voting**
- Any registered voter can request a mail ballot, no reason needed
- Available in: California, Colorado, Washington, Oregon, Arizona, and 30+ other states

**Step-by-Step Process**
✅ **Step 1 — Request your ballot**
- Apply online, by mail, or in person at your election office
- Deadlines vary: typically 7-15 days before Election Day
- Some states automatically send ballots to all registered voters

✅ **Step 2 — Receive your ballot**
- Arrives by mail 2-4 weeks before the election
- Includes ballot, inner envelope, outer envelope, and instructions

✅ **Step 3 — Complete your ballot**
- Read ALL instructions carefully
- Mark your choices clearly
- Sign the envelope exactly as your name appears on the registration
- Missing signatures are the #1 reason ballots are rejected!

✅ **Step 4 — Return your ballot**
- By mail (allow 1 week for delivery)
- Drop box locations (faster, more secure)
- In person at your election office or sometimes any polling place

✅ **Step 5 — Track your ballot**
- Most states let you track your ballot at vote.gov

Would you like to know what happens after your ballot is received and how it gets counted?""",

    "run for office|candidate|qualif|eligib|filing|how to run": """**How to Run for Political Office** 📣

Thinking about running? Here's the complete process:

**Federal Offices — Requirements**

🏛️ **US President**
- Natural-born US citizen
- At least 35 years old
- US resident for at least 14 years

🏛️ **US Senator**
- US citizen for at least 9 years
- At least 30 years old
- Resident of the state you represent

🏛️ **US Representative**
- US citizen for at least 7 years
- At least 25 years old
- Resident of the state (not required to live in the district)

**The Filing Process**
✅ **Step 1 — Declare your candidacy**
- File a Statement of Candidacy with the FEC (federal) or state election board (state/local)
- This is required once you raise or spend $5,000+

✅ **Step 2 — Pay filing fee or gather signatures**
- Filing fees vary: $100 to $35,000 depending on the office
- Alternative: collect a set number of voter signatures (petition)

✅ **Step 3 — Form a campaign committee**
- Open a dedicated campaign bank account
- Appoint a campaign treasurer
- Register with the FEC or state election authority

✅ **Step 4 — Report finances**
- All donations and expenditures must be publicly reported
- Quarterly reports to the FEC (federal candidates)

✅ **Step 5 — Win the primary → compete in the general**

Would you like to know more about campaign finance rules or how debates are organized?""",

    "winner|decided|majority|plurality|runoff|win": """**How Election Winners Are Determined** 🏆

Different elections use different rules to decide who wins. Here's a complete breakdown:

**1. Simple Plurality ("First Past the Post")**
- The candidate with the MOST votes wins
- Does NOT need a majority (over 50%)
- Used in: Most US congressional and state elections
- Example: Candidate A 40%, B 35%, C 25% → A wins

**2. Majority (50% + 1)**
- Must receive MORE than half of all votes cast
- If no one gets a majority → a runoff is held
- Used in: Presidential elections (via Electoral College), some Southern states

**3. Runoff Elections**
- Held when no candidate reaches the required threshold
- Top 2 candidates from the first round compete again
- Common in: Georgia, Louisiana, Texas (for primaries)
- Example: Georgia's 2021 Senate runoffs determined Senate control

**4. Ranked Choice Voting (RCV)**
- Voters rank candidates 1st, 2nd, 3rd choice
- If no majority on first count, last-place candidate eliminated
- Their votes redistribute to voters' second choices
- Repeat until someone gets 50%+
- Used in: Alaska, Maine, NYC, San Francisco

**5. Electoral College (Presidential only)**
- Need 270 of 538 electoral votes
- If no one reaches 270 → House of Representatives decides

**Tiebreakers**
In rare ties, most states use a coin flip, drawing of lots, or a special runoff.

Would you like me to explain how recounts work, or how the Electoral College decides a tie?""",

    "transition|inaugur|swear|handover|president.elect": """**Presidential Transition & Inauguration** 🎗️

After an election is certified, a carefully structured transition process begins.

**The Timeline**

✅ **November — Election Night**
News organizations call the race based on vote counts (unofficial)

✅ **November-December — Vote Certification**
States certify their official results (typically by late November)

✅ **December — Electoral College Meets**
Electors travel to their state capitals to formally cast electoral votes

✅ **January 6 — Congress Counts Electoral Votes**
Joint session of Congress counts and certifies the Electoral College results
The winner is officially declared President-elect

✅ **January 20 — Inauguration Day**
- The new President is sworn in at the US Capitol
- Takes the oath of office on a Bible, administered by the Chief Justice
- Delivers the Inaugural Address
- Officially becomes the 47th (or current number) President at noon

**The Transition Period (November–January)**
The outgoing administration must:
- Brief the incoming team on national security
- Transfer classified information
- Vacate the White House
- The GSA (General Services Administration) provides $6.3 million in transition funds

**What the President-elect does:**
- Names Cabinet members (must be confirmed by Senate)
- Builds White House staff
- Sets legislative priorities
- Receives daily intelligence briefings

Would you like to know more about how Cabinet confirmations work, or how a new President's first 100 days typically unfold?""",

    "how does.*work|explain|what is|tell me about|overview|process": """**The US Election Process — Complete Overview** 🏛️

Here's how the entire democratic election process works from start to finish:

**Phase 1: Voter Registration** 📝
Citizens register with their state to establish eligibility to vote. Deadlines are typically 15-30 days before Election Day. Visit vote.gov to register or check your status.

**Phase 2: Candidate Filing** 📋
Prospective candidates file official paperwork 6-12 months before the election, meet eligibility requirements, and form campaign committees registered with the FEC.

**Phase 3: Primary Elections** 🗳️
Held in spring of election year. Each party holds elections to choose their nominee. Voters select who will represent their party in the general election.

**Phase 4: Conventions & Nominations** 📣
Parties hold national conventions in summer. Delegates officially nominate the presidential/vice-presidential ticket. Party platforms are finalized.

**Phase 5: General Election Campaign** 📺
September–November. Nominees debate, campaign across the country, and make their case to all voters.

**Phase 6: Election Day** 🗳️
First Tuesday after the first Monday in November. Polls open 6am–8pm. All registered voters cast their ballots.

**Phase 7: Vote Counting & Certification** 🔢
Votes counted over days/weeks. States certify results. For president, Electoral College meets in December.

**Phase 8: Inauguration** 🎗️
New officeholders sworn in. For President: January 20th at the US Capitol.

What part of the election process would you like to explore in more detail?""",
}

def smart_response(message: str) -> str:
    """Match user message to best built-in response using keywords."""
    import re
    msg = message.lower().strip()

    # Find the best matching response
    best_match = None
    best_score = 0

    for pattern, response in RESPONSES.items():
        keywords = pattern.split("|")
        score = 0
        for kw in keywords:
            if re.search(kw, msg):
                score += 1
        if score > best_score:
            best_score = score
            best_match = response

    if best_match:
        return best_match

    # Generic fallback
    return """**CivicGuide — Election Process Assistant** 🏛️

I can answer questions about the entire US election process. Try asking me about:

📝 **Voter Registration** — *"How do I register to vote?"*
🏛️ **Election Day** — *"What happens on Election Day?"*
🗳️ **Primaries** — *"What is a primary election?"*
🎓 **Electoral College** — *"How does the Electoral College work?"*
🔢 **Vote Counting** — *"How are votes counted and certified?"*
✉️ **Mail-in Voting** — *"How does absentee voting work?"*
📣 **Running for Office** — *"How do you run for Congress?"*
🏆 **Winning** — *"How is an election winner decided?"*
🎗️ **Inauguration** — *"What happens after an election is certified?"*

You can also click any **Quick Topic** button above, or browse the **📅 Timeline** and **📖 Guides** tabs for structured information.

What would you like to learn about the election process?"""

