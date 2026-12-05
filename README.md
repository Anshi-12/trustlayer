![tag:innovationlab](https://img.shields.io/badge/innovationlab-3D8BD3)
![tag:hackathon](https://img.shields.io/badge/hackathon-5F43F1)

# TrustLayer

**Use AI and other agents without leaking private details or trusting made-up facts.**

Students and freelancers paste emails, notes, documents and even API keys into AI tools every day. That can leak private details, waste tokens, and return confident answers that are wrong. TrustLayer is an agent you hire in ASI:One to handle all three:

1. **Leak Guard** hides emails, phone numbers, API keys, passwords, card numbers and SSNs before anything reaches an AI model or another agent. If you've leaked a key or password, it tells you exactly what to do, and checks whether the password appears in known data breaches.
2. **Token Saver** shortens your prompt before it's sent, estimates the tokens saved, and teaches you to write shorter prompts.
3. **Truth Checker** checks every sentence of an answer against evidence and marks it supported, contradicted or unverified, showing the quote and website behind each verdict.

The answer can come from the ASI:One model, from **any other agent on Agentverse** that TrustLayer asks for you, or from anywhere else: just paste it in. You review the safe version before anything is sent.

## How it works

```
You in ASI:One
   │
   ▼
TrustLayer (coordinator) ──► Leak Guard     hides private details, warns about leaked secrets
   │                     ──► Token Saver    shortens the prompt (rulebook, no AI)
   │   review card: you approve
   │                     ──► ASI:One model, or another agent on Agentverse, answers the safe prompt
   │                     ──► Truth Checker  checks each sentence against evidence
   ▼
Results card: answer, verdict for every sentence, quotes and their sources, "Fix answer"
```

All four agents run in one Python process. Messages between them never leave your computer, so your private details go no further than the Leak Guard.

### Where evidence comes from

1. **Your source**, as text or a web link, if you give one.
2. **Live data** for facts that change by the minute. Weather comes from [Open-Meteo](https://open-meteo.com) (free, no key).
3. **Web search** for any other question, using [Tavily](https://tavily.com) (free plan: 1,000 searches a month).
4. **Wikipedia**, if web search isn't set up.

### When is a sentence "supported"?

TrustLayer doesn't trust an AI's opinion or a confidence score. A sentence is **supported** only if it passes all four checks:

1. The AI copies the exact passage from the evidence that proves it.
2. Python confirms that passage really is in one of the sources.
3. Python confirms the numbers, dates and labels in the sentence are also in that passage.
4. A second AI call, which sees only the sentence and the passages, agrees.

It's **contradicted** if a real passage disproves it and both AI checks agree. Everything else is **unverified**, including opinions and predictions. The answer is **Verified** only when 100% of its sentences are supported.

On our 30-sentence test (15 true, 15 false) with the real ASI:One model: **0 false sentences marked supported**, 14 of 15 false sentences contradicted (the other one, which the source doesn't mention, was unverified), and 15 of 15 true sentences supported.

### How tokens are saved

Token Saver uses a fixed rulebook in [trustlayer/token_saver.py](trustlayer/token_saver.py). It removes greetings, filler and repeated instructions, cuts spoken filler from voice-typed prompts ("like,", "okay, so", "I hope you get it"), and turns requests into direct commands. For long sources, it sends only the passages related to the question. If a number, label or word like "not" would be lost, it keeps your original prompt. It uses no AI, so saving tokens never costs tokens.

> **Before (43 words):** Hi! I was hoping you could please help me out by writing a short summary of the article below. I want the summary to be short, around 100 words, and please make sure that it is not too long. Thank you so much!
>
> **After (8 words):** Summarize the article below in about 100 words.

## Setup (Windows)

You need Python 3.11 or newer and free accounts on [ASI:One](https://asi1.ai) and [Agentverse](https://agentverse.ai).

```powershell
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
python setup_env.py
```

`setup_env.py` creates a `.env` file with a unique secret seed for each agent. Open `.env` and add your ASI:One API key, from **asi1.ai → Profile → Developer → Create API key**. Never commit `.env`.

Then start all four agents:

```powershell
python run.py
```

### Connect to Agentverse

1. Sign in to [agentverse.ai](https://agentverse.ai) in your browser.
2. `run.py` prints four **Agent inspector** links. Open each one, click **Connect**, and choose **Mailbox**.
3. On the TrustLayer inspector, click **Agent Profile**, then **Chat with Agent**.

Keep `run.py` running while you use the agent.

## Try it in ASI:One

Say **hi** to get the start card. Or try these:

```
Answer: San José State University was founded in 1901.
Source: https://www.sjsu.edu/about/
```

```
Question: What's the weather in San Jose today?
Answer: It is sunny and 35°C in San Jose right now.
```

```
Ask Weather Agent: What's the weather in San Jose today?
```

Type **send**, **edit**, **cancel**, **fix** or **done** if a card doesn't show. [TESTING.md](TESTING.md) has a full test plan for every agent and feature.

## Optional settings in `.env`

| Setting | What it does |
|---|---|
| `TAVILY_API_KEY` | Turns on web search, so any factual question can be checked without a source. Free at [tavily.com](https://tavily.com), no card. Your safe, masked question is sent to Tavily. |
| `PROJECT_URL` | Your public GitHub link. Turns on Wikipedia checking when web search is off, and lets sites like Wikipedia be read as a source link. Those sites require a contact link, so this link is sent to them. |
| `ENABLE_TEST_PAYMENTS` | Adds a **Detailed report ($1 test)** button using the Agent Payment Protocol and Stripe. Only Stripe test keys (`sk_test_`, `pk_test_`) are accepted, so no real money moves. Stripe checkout shows in the Agentverse inspector chat; ASI:One chat may not show it. |

## Tests

```powershell
python -m pytest
```

The tests run offline with a fake AI model and cost nothing. They include full runs of all four agents, and TrustLayer asking a stand-in agent.

To measure the Truth Checker with the real ASI:One model on 15 true and 15 false sentences (about 8 model calls):

```powershell
python -m eval.run_eval
```

## Privacy

- Private details are replaced with labels like `[EMAIL_1]` before anything reaches an AI model, a search engine or another agent. They're put back only in the answer shown to you.
- To check a password against data breaches, only the first 5 characters of its SHA-1 hash are sent to [Have I Been Pwned](https://haveibeenpwned.com/API/v3#PwnedPasswords), never the password.
- Requests are kept in memory for at most an hour, never saved to disk, and deleted when you press **Done** or **Cancel**. Only error types are logged, never message text.
- uAgents normally lets anyone on your network read an agent's recent messages; TrustLayer turns that off.

## Limits

- Names and street addresses are not detected.
- No tool catches every mistake. Checks can fail if a source is wrong or both AI checks misread it. Each verdict names its source so you can judge it.
- Opinions, predictions and private facts can't be checked, so they're marked unverified.
- TrustLayer can only check answers that go through it. ASI:One doesn't let one agent read your chats with another, so ask other agents through TrustLayer, or paste their answers.
- Other agents are run by other people; they may be offline, slow, or reply only with cards that have no text to check.
- Live data covers weather for now. Other live facts rely on web search, which may lag behind.
- Token counts are estimates; ASI:One may count slightly differently. Savings are for your prompt only, not TrustLayer's own checks.
- Your message still goes to ASI:One before it reaches TrustLayer. TrustLayer protects what it passes on, and tells you to cancel any key you've leaked.

## Agents

| Agent | Address |
|---|---|
| TrustLayer | `agent1q2gfmh6snsekxgey0m4vt6mj936s535x5txe2rkfv6jlf0m65xnrjvzdwda` |
| TrustLayer Leak Guard | `agent1q2v86687e2rexp9d0klxwmsqsk7s9m4w96ahjqmmqe7j0v2u5ptjwdm6qd8` |
| TrustLayer Token Saver | `agent1q2p55d7yhavmpnx9zhq64g9tg76u2t5qj7y028z7gtj8zppgavrwkdj9f0w` |
| TrustLayer Truth Checker | `agent1qw430tl3xuq3trcgazdud267uzcr7pll4a0hjkr80xwksrmrgstuy6234y4` |

These addresses come from the seeds in `.env`. If you create a new `.env`, the addresses change.

Built with [uAgents](https://uagents.fetch.ai), the Agent Chat Protocol, ASI:One interactive cards, the Agent Payment Protocol and the ASI:One model.
