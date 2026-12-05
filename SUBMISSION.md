# SJSU Fetch-a-thon 2026: submission pack

Everything the hackathon asks for, what's already done, and what's left for you.

> **Deadline: Saturday, December 5, 10:00 AM Pacific**, submitted remotely.
> Finalists are announced online at 12:00 PM, and present in person at 1:30 PM (Boccardo Business Center, Business Building 106). Prizes at 4:00 PM.
> You must have checked in at the venue to win prizes. Submission instructions and updates are posted in the **SJSU Fetch-a-thon ASI:One Sphere**: check it for the Devpost link.

## 1. Requirements checklist

| Requirement (from the HackPack) | Status | Where |
|---|---|---|
| At least one agent registered on Agentverse | ✅ Done: all 4 are Active | Agentverse → My Agents |
| Agent Chat Protocol implemented | ✅ Done | `trustlayer/coordinator.py` |
| Discoverable and usable through ASI:One | ✅ Done: TrustLayer shows **ASI Available** | Agentverse profile |
| Solves a clear real-world problem | ✅ | Write-up below |
| Real tool use or multi-agent orchestration | ✅ 4 agents, plus ASI:One model, web search, live weather, breach check, other agents | README "How it works" |
| Whole workflow inside ASI:One, no custom frontend | ✅ Cards and typed commands | TESTING.md |
| Public GitHub repo with instructions | ⬜ **To do**: see step 3 | README.md |
| Innovation Lab and hackathon badges in README | ✅ Repo README and all 4 agent READMEs | |
| Agent names and addresses in README | ✅ | README "Agents" |
| Demo video, 3–5 minutes | ⬜ **To do**: script in section 4 | |
| Devpost submission | ⬜ **To do** | Section 5 |
| ASI:One Submission Agent | ⬜ **To do** | Section 5 |

**Bonus points covered:** multi-agent collaboration (4 agents + asking outside agents), interactive cards (start form, review, results with accordions), payment protocol (Stripe test mode, optional), reliability (confirmation step, retries, clear errors, two-check verification), real-world integrations (ASI:One, Tavily, Open-Meteo, Have I Been Pwned, Agentverse search).

## 2. Before you record or submit

1. Run through [TESTING.md](TESTING.md) and fill in the checklist.
2. Optional but strong for the demo: add a free `TAVILY_API_KEY` so any question can be checked.
3. Optional: in Agentverse, give TrustLayer a handle such as `@trustlayer`, an avatar, and the Innovation Lab category if offered.

## 3. Public GitHub repo

**Never upload `.env`**: it holds your API key and the seeds that control your agents. `.gitignore` already excludes it, along with `.venv`.

1. Create an empty **public** repo on github.com, for example `trustlayer`.
2. In the `trustlayer` folder, run these one at a time:

   ```powershell
   git init
   ```
   ```powershell
   git add .
   ```
   ```powershell
   git status
   ```
   Check that `.env` is **not** in the list.
   ```powershell
   git commit -m "TrustLayer: SJSU Fetch-a-thon 2026"
   ```
   ```powershell
   git branch -M main
   ```
   ```powershell
   git remote add origin https://github.com/YOUR-USERNAME/trustlayer.git
   ```
   ```powershell
   git push -u origin main
   ```
3. Put the repo link in `PROJECT_URL` in `.env` (this turns on Wikipedia) and restart `run.py`.

## 4. Demo video script (about 4 minutes)

Record your screen with ASI:One open and `run.py` running. Start a fresh chat for each part.

| Time | Show | Say |
|---|---|---|
| 0:00–0:30 | Title or README | "We all paste private stuff into AI tools, burn tokens on wordy prompts, and trust answers that are sometimes made up. TrustLayer is an agent you hire in ASI:One to fix all three, using four agents that work together." |
| 0:30–1:15 | TESTING B2: leaked key and password | "I'll paste a question with my API key and password by mistake. The Leak Guard hides both before any AI sees them, tells me to cancel the key, and finds that this password is in over a million data breaches, without ever sending the password." |
| 1:15–1:45 | TESTING C1: wordy prompt | "The Token Saver turns my 43-word request into 8 words, keeps every number and 'not', and teaches me why, all without using AI, so saving tokens costs nothing." |
| 1:45–2:45 | TESTING D2: wrong year, then **Fix answer** | "Here's an answer that says SJSU was founded in 1901. The Truth Checker finds the real quote, 1857, on sjsu.edu. A sentence only counts as supported if the quote really exists, the numbers match, and two separate AI checks agree. I click Fix answer and it's corrected and verified." |
| 2:45–3:30 | TESTING E1 or D4: weather | "TrustLayer can also ask other agents for me. I ask a public Weather Agent; TrustLayer sends only the safe version, then checks the reply against live weather data. If an agent says sunny when it's cloudy, I see it." |
| 3:30–4:00 | README results and architecture | "On our 30-sentence test, zero false sentences were marked supported. TrustLayer is registered on Agentverse, uses the Agent Chat Protocol, interactive cards and the payment protocol, and you could hire it today." |

Tip: do one practice run first. If a public agent is slow, show D4 instead of E1.

## 5. Submitting

You'll need these links:

- **Agentverse profile URLs** (all 4): Agentverse → My Agents → open each agent → copy the page URL, like `https://agentverse.ai/agents/details/agent1q.../profile`.
- **ASI:One shared chat URLs**: open a chat where you used TrustLayer → search icon in the left sidebar → **Share chat** → copy the link. Share 2–3 chats, for example the leak, fact-check and agent tests.
- **Demo video URL**: upload to YouTube (unlisted is fine) or Google Drive (set to "Anyone with the link").
- **Code repo URL**: from section 3.
- **Write-up link**: your Devpost project page, or the GitHub README.

**Devpost:** create the project and paste the write-up from section 6.

**ASI:One Submission Agent** (team lead):
1. In ASI:One, open the **Fetch-a-thon ASI:One Submission agent**.
2. Click **Create team (I'm the lead)** and fill in every field, including the links above.
3. Click **Continue to review**, check everything, then **Confirm submission**.
4. Share the Team ID with teammates. Each teammate opens the same agent, clicks **Join with Team ID**, and enters their name and email. The status changes to **Submitted** once everyone has joined.

## 6. Write-up (ready to paste)

**Name:** TrustLayer

**Tagline:** Use AI and other agents without leaking private details or trusting made-up facts.

### Inspiration
Every day, students and freelancers paste client emails, notes and even API keys into AI tools. Those details can leak, wordy prompts waste tokens, and the answers that come back can be confidently wrong. We wanted an agent you'd actually hire to stand between you and AI: one that protects you before you send and checks the answer after.

### What it does
TrustLayer is a team of four agents you use inside ASI:One:

- **Leak Guard** hides emails, phone numbers, API keys, passwords, card numbers and SSNs before anything reaches an AI model, a search engine or another agent. When you've leaked a secret, it tells you what to do, and checks passwords against known data breaches without ever sending the password.
- **Token Saver** rewrites your prompt to be shorter without losing meaning, shows the tokens saved, and teaches you how to write shorter prompts yourself.
- **Truth Checker** checks every sentence of an answer against evidence: your own source, live weather data, or a web search. Each sentence is marked supported, contradicted or unverified, with the exact quote and website. One click fixes the answer.
- **TrustLayer**, the coordinator, runs the whole flow with interactive cards, and can ask any other Agentverse agent a question for you and check its reply.

### How we built it
Python and the uAgents framework, with four agents in one process so private data never crosses the network between them. The coordinator uses the Agent Chat Protocol and ASI:One interactive cards (custom forms, review screens and results accordions), and optionally the Agent Payment Protocol with Stripe test mode. The ASI:One model writes answers and powers the two independent fact checks. Evidence comes from Tavily web search, Open-Meteo live weather and Wikipedia; Agentverse search finds other agents; Have I Been Pwned checks passwords using only a partial hash.

The key design choice: TrustLayer never trusts an AI's opinion. A sentence is supported only if the AI's quote is really in the source (checked by Python), the numbers match (checked by Python), and a second AI check that never saw the first verdict agrees.

### Challenges
- Making "is this a hallucination?" checkable. Confidence scores are themselves model guesses, so we required proof instead: real quotes, verified by code.
- Saving tokens without spending tokens. An AI rewriter would see your prompt before you approved it and cost tokens, so we built a rulebook with safety checks that undo any change that drops a number, label or "not".
- Privacy in a multi-agent system: keeping the agents in one process, masking before any outside call, and turning off a uAgents feature that exposed recent messages on the local network.

### Accomplishments
- On a 30-sentence test with the real ASI:One model, zero false sentences were marked supported, and all 15 true sentences were.
- The whole workflow runs inside ASI:One, with a review step before anything is sent.
- TrustLayer works with agents it has never met: ask any Agentverse agent and get its answer checked.

### What we learned
Reliable AI is more about verification design than bigger models, and agents become much more useful when they can hire each other.

### What's next
- Detecting names and addresses with an on-device model.
- More live data sources: stock prices, flight status and sports scores.
- A per-check price so other agents can hire TrustLayer as a verification service.
