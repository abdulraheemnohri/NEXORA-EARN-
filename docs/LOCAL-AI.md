# Optional Local AI Engine

NEXORA EARN can use Ollama on the same computer. The core application works without Ollama and makes no cloud AI requests.

## Setup on Windows
1. Install Ollama from https://ollama.com/.
2. Start Ollama.
3. In a terminal, download a model suitable for your RAM, for example `ollama pull qwen2.5:3b`. Model sizes and memory requirements vary; check the model card before downloading.
4. Keep the default Ollama endpoint on localhost (127.0.0.1:11434).
5. Open NEXORA EARN and use the Local AI panel to check availability and generate drafts.

## Supported draft tasks
- Product descriptions
- README/software documentation
- Freelance proposal drafts
- Non-spam marketing post drafts
- Product idea reviews

## Privacy and safety
- Only loopback Ollama hosts are accepted.
- No API keys, cloud providers, remote hosts, browser automation or shell tools.
- User context is sent only to the local Ollama service.
- Generated text is returned as an unsaved draft. Review facts, licensing, pricing, security and claims before using it.
- Model output is untrusted text; it is never executed as code or treated as approval.
- Model availability, speed and quality depend on the installed model and PC hardware.
