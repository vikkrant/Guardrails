## ChatGPT Guardrails Demo

Simple Node.js/Express server that calls the ChatGPT API. Use this as a test harness for PCI/PII guardrails.

### 1. Prerequisites

- Node.js (v18+ recommended)
- npm (comes with Node)
- An OpenAI API key with access to ChatGPT models

### 2. Install dependencies

Open a terminal in the `chatgpt-guardrails-demo` folder and run:

```bash
npm install
```

If you prefer, you can also run:

```bash
npm install express openai dotenv
```

### 3. Configure environment variables

1. Copy `.env.example` to `.env`:

```bash
cp .env.example .env
```

On Windows PowerShell, you can use:

```powershell
Copy-Item .env.example .env
```

2. Edit `.env` and set your OpenAI key:

```env
OPENAI_API_KEY=sk-...
PORT=3000
```

### 4. Start the server

```bash
npm start
```

The server will listen on `http://localhost:3000`.

### 5. Test the `/chat` endpoint

Send a POST request to `/chat` with a standard ChatGPT-style `messages` array. For example, using `curl`:

```bash
curl -X POST http://localhost:3000/chat \
  -H "Content-Type: application/json" \
  -d '{
    "messages": [
      { "role": "system", "content": "You are a helpful assistant." },
      { "role": "user", "content": "Say hello and mention PCI/PII in a safe way." }
    ]
  }'
```

You should receive a JSON response like:

```json
{
  "id": "chatcmpl-...",
  "model": "gpt-4o-mini",
  "created": 1234567890,
  "message": {
    "role": "assistant",
    "content": "..."
  }
}
```

### 6. Hooking in your guardrails

- Put your PCI/PII detection/guard logic:
  - **Before** calling `/chat` (on the client or an upstream proxy) to sanitize inputs.
  - **After** receiving the response from `/chat` to scrub outputs.
- Because `/chat` is a thin wrapper over the ChatGPT API, it’s a good place to insert middleware, proxies, or observability hooks that your guardrails can use.

