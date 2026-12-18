# Python TCP Chat

A small desktop chat application with a multithreaded TCP server and a Pygame client, developed as an individual preparatory project for a university software engineering practicum (2025/26).

The server accepts multiple local clients, broadcasts messages, and maintains an online user list. The client handles incoming network messages in a background thread while displaying the conversation in a graphical interface.

## Features

- TCP client/server communication with Python's standard `socket` module.
- A dedicated server thread for each connected client and a background receive thread in each GUI client.
- Newline-delimited messages with buffering for partial or combined ASCII message frames.
- Join and leave notifications and an updated online user list.
- Lock-protected shared client, message, and user-list state.
- Pygame interface with word wrapping, recent-message display, input by keyboard, and a clickable send button.

## Architecture

```text
┌─────────────────────┐             ┌─────────────────────┐
│ Pygame client A     │◄─── TCP ───►│                     │
│ GUI + receive loop  │             │ Threaded server     │
└─────────────────────┘             │ Client registry     │
                                    │ Message broadcast   │
┌─────────────────────┐             │ Online user list    │
│ Pygame client B     │◄─── TCP ───►│                     │
│ GUI + receive loop  │             └─────────────────────┘
└─────────────────────┘
```

The first line from a client contains its username; subsequent lines contain chat messages. The server sends chat lines and three control messages:

| Control | Purpose |
| --- | --- |
| `[USERS] name1,name2` | Update the current online user list |
| `[JOIN] name` | Announce a new connection |
| `[LEAVE] name` | Announce a disconnection |

## Run locally

Python 3 and Pygame are required for the graphical client. From the repository directory, create a virtual environment and install the dependency:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

On Windows, activate with `.venv\Scripts\activate` instead in Command Prompt.

1. In a terminal, start the server:

   ```bash
   python server.py
   ```

2. In a second terminal, activate the same virtual environment and start the client:

   ```bash
   python client.py
   ```

   Enter a username in the terminal. The chat window then opens.

3. Start another client from a third terminal with a different username. Type a message and press Enter or click Send. Both clients should display the message and the online user list.

Both programs use `localhost:54320`. The demo is intended for local use, not public deployment.

## Network and protocol tests

Run the standard-library test suite from the repository directory:

```bash
python -m unittest discover -s tests -v
```

The suite covers two local TCP clients, message broadcasting, join/leave and user-list updates, buffered input, control-line parsing, and blank-message handling. It exercises the original server connection handler using local TCP sockets and the original client protocol functions using scripted socket data and a stub Pygame import. It does not exercise the Pygame rendering or the interactive GUI.

## Scope and next steps

This educational prototype is not a production messaging service. It has no authentication or encryption; online names are self-reported, message buffers are unbounded, and a slow client can block a broadcast while the server holds its lock. Both programs decode each socket chunk separately, so a split multibyte UTF-8 character may cause a decoding error. Duplicate usernames and long input also need stronger handling. These limitations are useful starting points for future improvements.

## Project provenance and sharing

The two Python modules retain the source content supplied for this portfolio, including course milestone comments, with only their filenames changed for navigation. The documentation, dependency file, ignore file, and protocol test suite were prepared after the course with AI assistance; the new tests were not part of the original assessed work.

The original course repository was distributed as a GitLab fork. Redistribution permissions for potential starter material and course solutions have not been established. This edition is intended for **private review** until the course's sharing rules and any third-party rights have been checked. No public licensing decision is made here.
