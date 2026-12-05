![tag:innovationlab](https://img.shields.io/badge/innovationlab-3D8BD3)
![tag:hackathon](https://img.shields.io/badge/hackathon-5F43F1)

# TrustLayer Leak Guard: PII redaction and API key leak detection

### 1. Summary

Leak Guard hides personal information and secrets in text before it reaches an AI model, a search engine or another agent. It's the privacy specialist in the TrustLayer multi-agent system. **To use it, chat with @trustlayer**, which calls Leak Guard for you.

### 2. Key features

- PII redaction: emails, phone numbers, credit card numbers (Luhn-checked) and US Social Security numbers become labels like `[EMAIL_1]`.
- API key leak detection: OpenAI, Anthropic, AWS, GitHub, Google, Slack and Stripe-style keys, JWTs and private keys.
- Password breach check with Have I Been Pwned. Only the first 5 characters of the password's SHA-1 hash are sent, never the password.
- Clear advice when a secret leaks, without repeating the secret.
- Pattern-based: no AI model sees your text.

### 3. Usage instructions

Chat with **@trustlayer** and paste text that contains private details, for example:

```
Question: Why does my login fail? My OpenAI key is sk-... and password: ...
```

**Output:** a review card listing what was hidden, with a red Leaked warning for each exposed key or password.

### 4. Use cases

- Ask an AI about client emails without exposing contact details.
- Catch an API key or password pasted into a chat by mistake.
- Check whether a password appears in known data breaches.

### 5. Limitations

Names and street addresses are not detected. Only TrustLayer's own agents use Leak Guard's message format.

### 6. Metadata and credits

Part of TrustLayer by Anshita Shah, SJSU Fetch-a-thon 2026. Code: https://github.com/Anshi-12/trustlayer
