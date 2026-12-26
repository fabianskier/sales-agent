# What it is

Sales Agent takes orders by chat for a fictional distributor in Paraguay. A shop writes the way it would to its sales rep, an AI
agent prepares the order slip, and a person confirms it with a button.

<Video />

The video is two minutes long, with English narration and captions. The answers are from Claude Haiku 5.5, unedited.

**The main idea is that the model proposes and the code decides.** Claude understands the message, but prices, totals, stock, dates
and permissions always come from ordinary, tested code. The model cannot confirm an order.

The products, shops and people are invented. The application and its agent speak Spanish, so the messages and screenshots on this site
are in Spanish, with their meaning in English.

## Run it on your computer

You need [Docker](https://docs.docker.com/get-started/get-docker/) installed and open. On macOS or Linux:

```sh
git clone https://github.com/fabianskier/sales-agent.git
cd sales-agent
./demo
```

When it finishes, it shows a password and opens <http://127.0.0.1:8080>. Every run starts from zero, with 40 example orders. To stop
it:

```sh
./demo stop
```

### The Anthropic key

The chat needs an [Anthropic key](https://platform.claude.com/), and each message is billed to that account. In our tests, 20 messages
cost about USD 0.015. Copy `.env.example` as `.env` and put the key there:

```sh
ANTHROPIC_API_KEY=your-key
```

You can also look around without a key: you order from a catalog, and the example orders and chats are there to read.

### If something does not start

| What happens | What to do |
|---|---|
| Port 8080 is taken | `DEMO_PORT=8090 ./demo` |
| Anthropic rejects the key | Correct it in `.env` and run `./demo` again |
| You use Windows | Run it inside [WSL](https://learn.microsoft.com/windows/wsl/install). We have only tried it on macOS |

Once it is running, continue with the [guided tour](/en/recorrido).
