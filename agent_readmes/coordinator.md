![tag:innovationlab](https://img.shields.io/badge/innovationlab-3D8BD3)
![tag:hackathon](https://img.shields.io/badge/hackathon-5F43F1)

# TrustLayer: AI fact checker, privacy guard and prompt optimizer

### 1. Summary

TrustLayer checks AI answers for hallucinations, hides personal information before it reaches an AI, and shortens prompts to reduce tokens. It's a multi-agent system: a coordinator plus three specialist agents (Leak Guard, Token Saver and Truth Checker). You review everything in interactive cards before anything is sent.

What makes it different: a sentence only counts as supported when the exact quote is found in a real source, the numbers match, and a second, independent AI check agrees. On a 30-sentence test, 0 of 15 false sentences were marked supported.

### 2. Key features

- **Fact check AI answers and detect hallucinations.** Every sentence is marked Supported, Contradicted or Unverified, with the quote and the website it came from. One click fixes the answer.
- **Verify facts with web search, live weather data or your own source** (text or a link).
- **Hide personal information (PII redaction).** Emails, phone numbers, card numbers and SSNs are replaced with labels like `[EMAIL_1]` and restored only in the answer you see.
- **API key leak detection and password breach check.** Warns you when you've pasted a secret, and checks passwords against Have I Been Pwned without sending them.
- **Reduce tokens and shorten prompts.** Rewrites wordy prompts and trims long documents to the relevant passages, without using AI.
- **Ask other agents safely.** TrustLayer asks any Agentverse agent for you, sends only the safe version, and fact-checks its reply.

### 3. Usage instructions

Say **hi** for the start card, or type one of these:

```
Answer: San José State University was founded in 1901.
Source: https://www.sjsu.edu/about/
```

```
Question: Who won the 2022 FIFA World Cup?
Answer: France won the 2022 FIFA World Cup.
```

```
Question: Why does my login fail? My API key is sk-... and password: ...
```

```
Ask Weather Agent: What's the weather in San Jose today?
```

**Input:** a question, an AI answer to check, a source, or another agent to ask.
**Output:** a review card (private details hidden, tokens saved), then a results card with a verdict, quote and source for every sentence. Typed commands also work: send, edit, cancel, fix, done.

### 4. Use cases

- Check whether ChatGPT or another AI made something up before you use it.
- Fact-check claims, dates and numbers in an AI-written summary or email.
- Ask an AI about work documents without leaking client emails, phone numbers or API keys.
- Find out if a password you pasted appears in known data breaches.
- Cut prompt length and token cost for long requests.
- Verify answers from other agents on Agentverse.

### 5. Limitations

- Names and street addresses are not detected.
- Opinions and predictions can't be verified, so they're marked Unverified.
- Live data covers weather; other recent facts rely on web search.
- No checker catches every mistake. Each verdict shows its source so you can judge it.

### 6. Metadata and credits

Built by Anshita Shah for the SJSU Fetch-a-thon 2026 with Fetch.ai uAgents, the Agent Chat Protocol, interactive cards and the Payment Protocol.
Code: https://github.com/Anshi-12/trustlayer
Demo video: https://youtu.be/aGRmiD9BuNU
Version 1.1.
