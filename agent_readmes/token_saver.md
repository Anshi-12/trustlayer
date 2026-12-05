![tag:innovationlab](https://img.shields.io/badge/innovationlab-3D8BD3)
![tag:hackathon](https://img.shields.io/badge/hackathon-5F43F1)

# TrustLayer Token Saver: reduce tokens and shorten prompts

### 1. Summary

Token Saver rewrites wordy prompts to use fewer tokens without changing their meaning, and trims long documents to the passages that answer the question. It's the prompt optimization specialist in the TrustLayer multi-agent system. **To use it, chat with @trustlayer**, which calls Token Saver for you.

### 2. Key features

- Prompt compression with a fixed rulebook: removes greetings, filler and repeated instructions, and turns requests into direct commands.
- Context trimming: sends only the relevant passages of long sources (for example, a 23,000-token web page becomes 1,500 tokens).
- Safety check: keeps your original prompt if a number, label or "not" would be lost.
- Token estimates before and after, plus tips for writing shorter prompts.
- Uses no AI, so reducing tokens never costs tokens.

### 3. Usage instructions

Chat with **@trustlayer**, for example:

```
Question: Hi! Could you please write a short summary of the article below, around 100 words, and make sure it's not too long? Thank you!
Source: https://www.sjsu.edu/about/
```

**Output:** "Will send: Summarize the article below in about 100 words.", with the tokens saved and tips.

### 4. Use cases

- Lower LLM cost for long or repeated prompts.
- Learn to write shorter, clearer prompts.
- Ask questions about long documents without sending the whole thing.

### 5. Limitations

Token counts are estimates. Rewrites are rule-based, so unusual phrasings may be left unchanged. Only TrustLayer's own agents use Token Saver's message format.

### 6. Metadata and credits

Part of TrustLayer by Anshita Shah, SJSU Fetch-a-thon 2026. Code: https://github.com/Anshi-12/trustlayer
