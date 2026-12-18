import sys
import socket
import threading
import pygame

HOST = "localhost"
PORT = 54320

# GUI settings
SCREEN_WIDTH = 600
SCREEN_HEIGHT = 400
BG_COLOR = (247, 251, 247) # Very light green
TEXT_COLOR = (0, 0, 0) # Black
INPUT_BOX_COLOR = (234, 244, 235) # Panel light green
BORDER_COLOR    = (184, 202, 186) # low-sat green border
BUTTON_COLOR = (255, 255, 255) # White
BUTTON_BORDER_COLOR = (64, 158, 75) # Green
BUTTON_HOVER_COLOR = (242, 250, 244) # light green on hover
BUTTON_TEXT_COLOR = (64, 158, 75) #Green

FONT_SIZE = 20
TITLE_FONT_SIZE = 18
RADIUS = 12
PAD = 12

def draw_panel(surf, rect, fill_color, border_color, radius=RADIUS, border_width=1):
    """ Draws a rounded panel with 1px border."""
    if border_width > 0:
        pygame.draw.rect(surf, border_color, rect, border_radius=radius)
        inner = rect.inflate(-2*border_width, -2*border_width)
        pygame.draw.rect(surf, fill_color, inner, border_radius=max(0, radius - border_width))
    else:
        pygame.draw.rect(surf, fill_color, rect, border_radius=radius)

messages = [] # Store received messages (Thread A)
message_lock = threading.Lock() # Create a lock for the messages list.

# Milestone 3.1
# User list (updated by receiver thread)
users = []
users_lock = threading.Lock()

# This list is used to store the processed (word-wrapped) lines.
display_lines = []
# A counter that tells us which message in the messages list we have processed up to.
processed_message_counter = 0

def receive_messages(sockett):
  """ Background thread: continuously receives messages from the server and prints them."""
  buffer = ""
  while True:
      try:
          data = sockett.recv(1024)
          if not data:
              with message_lock:
                messages.append("Connection closed")
                break

          buffer += data.decode("utf-8")

          # Process data line by line to handle message sticking and splitting issues.
          while "\n" in buffer:
              line, buffer = buffer.split("\n", 1)
              message_text = line.strip()
              if not message_text:
                  continue
              # Milestone 3.1
              # Handle simple control lines for user list
              if message_text.startswith("[USERS] "):
                  # Support comma separation with or without spaces
                  raw_names = [n.strip() for n in message_text[8:].split(',') if n.strip()]
                  with users_lock:
                      users[:] = raw_names
                  continue
              if message_text.startswith("[JOIN] "):
                  name = message_text[7:].strip()
                  if name:
                      with users_lock:
                          if name not in users:
                              users.append(name)
                  # Also display the join message in the chat window.
                  with message_lock:
                      messages.append(f"---{name} has joined the chat---")
                  continue
              if message_text.startswith("[LEAVE] "):
                  name = message_text[8:].strip()
                  if name:
                      with users_lock:
                          try:
                              users.remove(name)
                          except ValueError:
                              pass
                  # Also display the leave message in the chat window.
                  with message_lock:
                      messages.append(f"---{name} has left the chat---")
                  continue

              # Normal chat line (normal chat message content)
              with message_lock:
                  messages.append(message_text)

      except socket.error:
          with message_lock:
            messages.append("Connection error")
          break

def draw_display_lines(screen, font, chat_area_rect):
    """  Milestone 2B.1 + 2B.2: Draw the last few lines that have already been word-wrapped  """
    font_height = int(font.get_linesize() * 1.10) ## slightly more line spacing
    # # Subtract 10px of padding to keep the text slightly away from the border
    max_lines = (chat_area_rect.height - 2 * PAD) // font_height # Calculate how many lines we can display.

    lines_to_render = []
    lines_to_render = display_lines[-max_lines:] # Only show the last N messages.

    # Render line by line.
    y_pos = chat_area_rect.y + PAD # Starting Y coordinate
    x_pos = chat_area_rect.x + PAD
    for line in lines_to_render:
        line_surface = font.render(line, True, TEXT_COLOR)
        screen.blit(line_surface, (x_pos, y_pos))
        y_pos += font_height # Move to the next line.

# Milestone 3.2
def draw_user_list(screen, font_title, font_body, rect):
    """ Draw the user list on the right side."""
    draw_panel(screen, rect, INPUT_BOX_COLOR, BORDER_COLOR, radius=RADIUS, border_width=1)

    y = rect.y + PAD
    title = font_title.render("Online Users:", True, TEXT_COLOR)
    screen.blit(title, (rect.x + PAD, y))
    y += int(font_body.get_linesize() * 1.2)

    line_y = y + 4
    pygame.draw.line(screen, BORDER_COLOR, (rect.x + PAD, line_y), (rect.right - PAD, line_y), 1)
    y = line_y + 10

    # names
    names_copy = []
    with users_lock:
        names_copy = list(users)

    line_height = int(font_body.get_linesize() * 1.18)
    max_lines = (rect.height - (y - rect.y) - PAD) // line_height
    for name in names_copy[:max_lines]:
        line = font_body.render(name, True, TEXT_COLOR)
        screen.blit(line, (rect.x + PAD, y))
        y += font_body.get_linesize()

# Milestone 2C
def send_message(sockett, message_text):
    """ # Checks, formats, and sends a message to the server """
    message_to_send = message_text.rstrip()
    if not message_to_send:
        return
    try:
        sockett.sendall(f"{message_to_send}\n".encode('utf-8'))
    except socket.error as e:
        print(f"Socket error: {e}")
        # We could also show this error in the chat.
        with message_lock:
            messages.append("Socket error: Failed to send message")


def main():
    global processed_message_counter # We need 'global' because we modify the counter inside main().

    # Create and connect socket.
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)

    # Connect to the server
    s.connect((HOST, PORT))

    # Milestone 1A.1 + 1A.2
    # Ask for user name
    name = input("Please enter your name: ").rstrip()
    if not name:
      name = "Anonymous"

    # send the name as the first message
    s.sendall(f"{name}\n".encode("utf-8"))

    # Milestone 1B.3
    # Start a separate thread dedicated to receiving messages.
    thread = threading.Thread(target=receive_messages, args=(s,))
    thread.daemon = True
    thread.start()

    # Initialize PyGame GUI
    pygame.init()
    pygame.display.set_caption(f"🐼🐶SEP WS Chat GUI - {name}")
    screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
    pygame.font.init()
    try:
        font = pygame.font.SysFont("Helvetica", FONT_SIZE)

    except Exception:
        font = pygame.font.Font(None, FONT_SIZE)

    clock = pygame.time.Clock()

    # Define the interface areas (Milestone 2A.1 a, b, c)
    #Milestone 3.1
    USERLIST_WIDTH = 160
    GAP = 16 # visual separation between chat and user list
    # (a) Chat display area (chat area shrinks to make room for the user list on the right)
    chat_area_rect = pygame.Rect(20, 20, SCREEN_WIDTH - 40 - USERLIST_WIDTH - GAP, SCREEN_HEIGHT - 120)
    user_list_rect = pygame.Rect(chat_area_rect.right + GAP, 20, USERLIST_WIDTH, SCREEN_HEIGHT - 120)
    # (b) Text input area
    input_area_rect = pygame.Rect(20, SCREEN_HEIGHT - 80, SCREEN_WIDTH - 160, 40)
    # (c) Send button area
    send_button_rect = pygame.Rect(SCREEN_WIDTH - 120, SCREEN_HEIGHT - 80, 100, 40)

    # Store the user’s current input
    current_input = ""

    # Main event loop of PyGame
    running = True

    while running:
        # Word-wrapping processing (Milestone 2B.2)
        new_raw_messages = []
        with message_lock:
            # Check if there are any new unprocessed messages.
            if processed_message_counter < len(messages):
                new_raw_messages = messages[processed_message_counter:]
                # Update the counter
                processed_message_counter = len(messages)
        # Process these new messages outside the lock so the receiver thread won’t get blocked.
        for raw_message in new_raw_messages:
            # This is the word-wrapping algorithm.
            words = raw_message.split(" ")
            current_line = ""
            # The available width of the chat box (minus padding on both sides).
            max_width = chat_area_rect.width -10

            for word in words:
                test_line = current_line + word + " "
                # Check the rendered width.
                if font.size(test_line)[0] < max_width:
                    current_line = test_line # Width is sufficient, keep adding.
                else:
                    # The line is full, store it (remove trailing spaces).
                    display_lines.append(current_line.rstrip())
                    # Start a new line for the new word.
                    current_line = word + " "
            # Store the last remaining line as well.
            display_lines.append(current_line.rstrip())

        """ Event handling """
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            # Keyboard input event
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    running = False
                elif event.key == pygame.K_BACKSPACE:
                    current_input = current_input[:-1]
                elif event.key == pygame.K_RETURN:
                    # Temporarily add to local messages for testing GUI
                    # Milestone 2C
                    send_message(s, current_input)
                    # Clear the input box right after sending
                    current_input = ""
                else:
                    current_input += event.unicode
            # Mouse click event
            elif event.type == pygame.MOUSEBUTTONDOWN:
                if event.button == 1: # 1 means the left mouse button
                    mouse_pos = pygame.mouse.get_pos()
                    # Check whether the click occurred on the ‘Send’ button.
                    if send_button_rect.collidepoint(mouse_pos):
                        # Milestone 2C
                        send_message(s, current_input)
                        current_input = ""

        # Draw the interface
        # Fill the background color
        screen.fill(BG_COLOR)

        # draw chat area border
        draw_panel(screen, chat_area_rect, INPUT_BOX_COLOR, BORDER_COLOR, radius=RADIUS, border_width=1)

        draw_display_lines(screen, font, chat_area_rect)

        # Draw the input box
        draw_panel(screen, input_area_rect, INPUT_BOX_COLOR, BORDER_COLOR, radius=RADIUS, border_width=1)


        # The input box also needs horizontal scrolling (2B.2).
        # Render and draw the text inside the input box.
        input_surface = font.render(current_input, True, TEXT_COLOR)
        input_rect = input_surface.get_rect()

        # If the text width > input box width
        padding = PAD
        if input_rect.width > input_area_rect.width - (2 * padding):
            # Only draw the ending part of the text.
            # Calculate the x coordinate so that the text’s right end aligns with the right edge of the input box.
            x_offset = input_area_rect.width - (input_rect.width + padding) # x_offset is a negative value (moves left) when text is too long.
            screen.blit(input_surface, (input_area_rect.x + x_offset, input_area_rect.y + 6))
        else:
            # otherwise displayed normally.
            # Draw the text inside the input box (with a little padding).
            screen.blit(input_surface, (input_area_rect.x + padding, input_area_rect.y + 6))

        # user list
        draw_user_list(screen, font, font, user_list_rect)

        # Draw the Send button
        mouse_over = send_button_rect.collidepoint(pygame.mouse.get_pos())
        btn_fill = BUTTON_HOVER_COLOR if mouse_over else BUTTON_COLOR
        draw_panel(screen, send_button_rect, btn_fill, BUTTON_BORDER_COLOR, radius=RADIUS, border_width=1)
        send_surface = font.render("Send", True, BUTTON_TEXT_COLOR)
        # Center the button text; it looks better that way.
        text_rect = send_surface.get_rect(center = send_button_rect.center)
        screen.blit(send_surface, text_rect)

        # Update the entire screen
        pygame.display.update()

        # Limit the frame rate
        clock.tick(60)

    s.close()
    print("Disconnected.")
    pygame.quit()
    sys.exit()

if __name__ == "__main__":
  main()

