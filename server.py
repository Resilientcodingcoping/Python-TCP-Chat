import socket
import threading

HOST = "localhost"
PORT = 54320

# Milestone 1B.1 + 1B.2
# List to store all client sockets
clients = []
client_names = {} # socket -> name
lock = threading.Lock()

def broadcast(message: str):
    """ Sends messages to all clients (safe)."""
    # Ensure that each message is separated by a newline.
    if not message.endswith("\n"):
        message += "\n"
    msg = message.encode('utf-8')
    with lock:
        # Create a copy of the list for iteration to avoid modifying the list while iterating over it.
        for client in list(clients):
            try:
                client.sendall(msg)
            except Exception:
                # Drop broken sockets
                try:
                    clients.remove(client)
                except ValueError:
                    pass
                try:
                    name = client_names.pop(client, None)
                except Exception:
                    name = None
                try:
                    client.close()
                except Exception:
                    pass
                pass

# Milestone 3.2
def send_users_list(to_sock = None):
    """Send [USERS] control line"""
    with lock:
        names = list(client_names.values())
    line = "[USERS] " + ",".join(names) + "\n"
    if not line.endswith("\n"):
        line += "\n"
    if to_sock:
        # Send only to specific people (newly joined users).
        try:
            to_sock.sendall(line.encode('utf-8'))
        except Exception:
            pass
    else:
        # Broadcast to everyone.
        broadcast(line)

def handle_client(conn, addr):
    """For each client this method runs in a separate thread."""
    client_name = None
    print("Connected by", addr)
    buffer = ""
    try:
        # Milestone 1A.4 (test)
        # Wait for the first message of the name from the client
        # Wait until a newline character \n appears in the buffer.
        while "\n" not in buffer:
            data = conn.recv(1024)
            if not data:
                return
            buffer += data.decode("utf-8")

        # Extract the first line (i.e., the username).
        name_line, buffer = buffer.split("\n", 1)
        client_name = name_line.strip()
        if not client_name:
            client_name = "Anonymous"

        # Register the client.
        with lock:
            clients.append(conn) # Add the new client's connection to the list
            client_names[conn] = client_name
        print(f"{addr} - {client_name}")

        # Notify everyone that a new user has joined.
        broadcast(f"[JOIN] {client_name}")
        # Send the current user list to the new user.
        send_users_list(to_sock = conn)
        # Broadcast the updated user list to the others.
        send_users_list()


        # Process the remaining or newly arrived messages in the buffer.
        while True:
            if "\n" not in buffer:
                data = conn.recv(1024)
                if not data:
                    break
                buffer += data.decode("utf-8")
            while "\n" in buffer:
                message_line, buffer = buffer.split("\n", 1)
                message = message_line.strip()
                if message:
                    print(f"{client_name}: {message}")
                    # Broadcast to everyone.
                    broadcast(f"{client_name}: {message}")

    except Exception as e:
        print(f"{addr} (Name: {client_name}) error: {e}.")

    finally:
        # When the client disconnected this block will execute
        with lock:
            if conn in clients:
                clients.remove(conn)
            if conn in client_names:
                client_names.pop(conn, None)
        if client_name:
            broadcast(f"[LEAVE] {client_name}")
            send_users_list() # update
        try:
            conn.close()
        except Exception:
            pass

def main():
    # Set up the Main Server
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    s.bind((HOST, PORT))
    s.listen() # empty or > 1

    print(f"Listening on {HOST}:{PORT}")

    # Loop to accept new connections
    while True:
        # Wait for one connection
        conn, addr = s.accept()
        # Start a new thread to handle this client
        thread = threading.Thread(target=handle_client, args=(conn,addr), daemon=True)
        thread.start()

if __name__ == "__main__":
    main()