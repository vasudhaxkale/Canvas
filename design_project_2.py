import cv2
import mediapipe as mp
import numpy as np
import os
import warnings
from datetime import datetime

# Suppress specific warnings
warnings.filterwarnings('ignore', category=UserWarning, module='google.protobuf.symbol_database')

# Suppress TensorFlow logs
os.environ['TF_CPP_MIN_LOG_LEVEL'] = '3'
os.environ['TF_ENABLE_ONEDNN_OPTS'] = '0'

# Initialize Mediapipe hands module
mp_hands = mp.solutions.hands
hands = mp_hands.Hands(min_detection_confidence=0.8, min_tracking_confidence=0.8)
mp_drawing = mp.solutions.drawing_utils

# Capture video from webcam
cap = cv2.VideoCapture(0)
if not cap.isOpened():
    print("Error: Could not open video stream.")
    exit()

# Set higher resolution for better accuracy
cap.set(cv2.CAP_PROP_FRAME_WIDTH, 1280)
cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 720)

# Create a blank whiteboard canvas
canvas = np.ones((720, 1280, 3), dtype="uint8") * 255
drawing_color = (0, 0, 0)  # Default to black

# Define variables for drawing
prev_x, prev_y = None, None
last_known_x, last_known_y = None, None
is_drawing = True
brush_size = 3
eraser_size = 40

# Create a modern interface
class Interface:
    def __init__(self):
        self.sidebar_width = 80
        self.button_height = 60
        self.padding = 10
        
        # Color palette (RGB format)
        self.colors = {
            'Black': (0, 0, 0),
            'White': (255, 255, 255),
            'Red': (255, 50, 50),
            'Blue': (50, 50, 255),
            'Green': (50, 255, 50),
            'Yellow': (255, 255, 50),
            'Purple': (255, 50, 255),
            'Orange': (255, 165, 0)
        }
        
        # Tools
        self.tools = {
            'brush': {'icon': '✏️', 'active': True},
            'eraser': {'icon': '🧽', 'active': False},
        }
        
        # Create buttons dictionary
        self.buttons = {}
        
        # Add color buttons
        y_pos = self.padding
        for color_name, color_value in self.colors.items():
            self.buttons[color_name] = {
                'pos': ((10, y_pos), (self.sidebar_width - 10, y_pos + self.button_height)),
                'color': color_value,
                'type': 'color'
            }
            y_pos += self.button_height + self.padding
        
        # Add tool buttons
        self.buttons['Clear'] = {
            'pos': ((10, 600), (self.sidebar_width - 10, 660)),
            'color': (200, 200, 200),
            'type': 'action'
        }
        
        # Add save button
        self.buttons['Save'] = {
            'pos': ((10, 670), (self.sidebar_width - 10, 710)),
            'color': (150, 150, 150),
            'type': 'action'
        }
        # Function to update brush size and eraser size
        def update_brush_size(value):
            global brush_size
            brush_size += value
            brush_size = max(1, brush_size)  # Ensure brush size doesn't go below 1
            print(f"Brush size: {brush_size}")

        def update_eraser_size(value):
            global eraser_size
            eraser_size += value
            eraser_size = max(1, eraser_size)  # Ensure eraser size doesn't go below 1
            print(f"Eraser size: {eraser_size}")

        # Create a control panel for adjusting brush and eraser size
        cv2.createButton("Increase Brush Size", lambda *args: update_brush_size(1), None, cv2.QT_PUSH_BUTTON, 0)
        cv2.createButton("Decrease Brush Size", lambda *args: update_brush_size(-1), None, cv2.QT_PUSH_BUTTON, 0)
        cv2.createButton("Increase Eraser Size", lambda *args: update_eraser_size(5), None, cv2.QT_PUSH_BUTTON, 0)
        cv2.createButton("Decrease Eraser Size", lambda *args: update_eraser_size(-5), None, cv2.QT_PUSH_BUTTON, 0)



    def draw(self, frame):
        # Draw semi-transparent sidebar background
        overlay = frame.copy()
        cv2.rectangle(overlay, (0, 0), (self.sidebar_width, 720), (240, 240, 240), -1)
        cv2.addWeighted(overlay, 0.8, frame, 0.2, 0, frame)
        
        # Draw buttons
        for button_name, button_info in self.buttons.items():
            (x1, y1), (x2, y2) = button_info['pos']
            color = button_info['color']
            
            # Draw button background
            if button_info['type'] == 'color':
                # Draw color preview circle
                center = (x1 + (x2-x1)//2, y1 + (y2-y1)//2)
                radius = min((x2-x1)//2, (y2-y1)//2) - 5
                cv2.circle(frame, center, radius, color, -1)
                cv2.circle(frame, center, radius, (200, 200, 200), 1)
            else:
                # Draw action button
                cv2.rectangle(frame, (x1, y1), (x2, y2), color, -1)
                cv2.rectangle(frame, (x1, y1), (x2, y2), (150, 150, 150), 1)
                # Add text
                text_size = cv2.getTextSize(button_name, cv2.FONT_HERSHEY_SIMPLEX, 0.5, 2)[0]
                text_x = x1 + (x2-x1)//2 - text_size[0]//2
                text_y = y1 + (y2-y1)//2 + text_size[1]//2
                cv2.putText(frame, button_name, (text_x, text_y), 
                          cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 0, 0), 2)
    def draw(event, x, y, flags, param):
        global prev_x, prev_y, is_drawing, brush_size, eraser_size, last_known_x, last_known_y

        if event == cv2.EVENT_LBUTTONDOWN:
            is_drawing = True
            prev_x, prev_y = x, y

        elif event == cv2.EVENT_MOUSEMOVE:
            if is_drawing:
                if cv2.waitKey(1) & 0xFF == ord('e'):  # Eraser mode
                    cv2.circle(canvas, (x, y), eraser_size, (255, 255, 255), -1)
            else:  # Drawing mode
                cv2.line(canvas, (prev_x, prev_y), (x, y), (0, 0, 0), brush_size)
            prev_x, prev_y = x, y
            last_known_x, last_known_y = x, y

        elif event == cv2.EVENT_LBUTTONUP:
            is_drawing = False


    def handle_click(self, x, y):
        global drawing_color, canvas
        for button_name, button_info in self.buttons.items():
            (x1, y1), (x2, y2) = button_info['pos']
            if x1 <= x <= x2 and y1 <= y <= y2:
                if button_info['type'] == 'color':
                    drawing_color = button_info['color']
                elif button_name == 'Clear':
                    canvas = np.ones((720, 1280, 3), dtype="uint8") * 255
                elif button_name == 'Save':
                    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                    filename = f"drawing_{timestamp}.png"
                    cv2.imwrite(filename, canvas)
                return True
        return False

# Create interface instance
interface = Interface()

# Previous functions remain the same
def is_thumb_pulled(hand_landmarks):
    thumb_tip = hand_landmarks.landmark[mp_hands.HandLandmark.THUMB_TIP]
    thumb_ip = hand_landmarks.landmark[mp_hands.HandLandmark.THUMB_IP]
    thumb_mcp = hand_landmarks.landmark[mp_hands.HandLandmark.THUMB_MCP]
    index_tip = hand_landmarks.landmark[mp_hands.HandLandmark.INDEX_FINGER_TIP]
    return thumb_tip.x < index_tip.x

def is_palm_open(hand_landmarks):
    fingers = [
        mp_hands.HandLandmark.THUMB_TIP,
        mp_hands.HandLandmark.INDEX_FINGER_TIP,
        mp_hands.HandLandmark.MIDDLE_FINGER_TIP,
        mp_hands.HandLandmark.RING_FINGER_TIP,
        mp_hands.HandLandmark.PINKY_TIP
    ]
    return all(hand_landmarks.landmark[f].y < hand_landmarks.landmark[f-1].y for f in fingers[1:])

def smooth_coordinates(new_x, new_y, prev_x, prev_y, alpha=0.5):
    if prev_x is None or prev_y is None:
        return new_x, new_y
    smoothed_x = int(alpha * new_x + (1 - alpha) * prev_x)
    smoothed_y = int(alpha * new_y + (1 - alpha) * prev_y)
    return smoothed_x, smoothed_y

try:
    while True:
        ret, frame = cap.read()
        if not ret:
            break

        frame = cv2.flip(frame, 1)
        rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        results = hands.process(rgb_frame)

        if results.multi_hand_landmarks:
            for hand_landmarks in results.multi_hand_landmarks:
                # Draw hand landmarks
                mp_drawing.draw_landmarks(frame, hand_landmarks, mp_hands.HAND_CONNECTIONS,
                    landmark_drawing_spec=mp_drawing.DrawingSpec(color=(0, 255, 0), thickness=2, circle_radius=2))

                # Get index finger tip position
                index_finger_tip = hand_landmarks.landmark[mp_hands.HandLandmark.INDEX_FINGER_TIP]
                x, y = int(index_finger_tip.x * frame.shape[1]), int(index_finger_tip.y * frame.shape[0])
                x = np.clip(x, 0, frame.shape[1] - 1)
                y = np.clip(y, 0, frame.shape[0] - 1)

                # Handle interface interactions
                if interface.handle_click(x, y):
                    continue

                # Check palm open for erasing
                if is_palm_open(hand_landmarks):
                    cv2.circle(canvas, (x, y), eraser_size, (255, 255, 255), -1)
                    continue

                # Check thumb position for drawing/not drawing
                if is_thumb_pulled(hand_landmarks):
                    is_drawing = False
                else:
                    is_drawing = True

                # Smooth coordinates
                x, y = smooth_coordinates(x, y, prev_x, prev_y)
                last_known_x, last_known_y = x, y

                if prev_x is not None and prev_y is not None and is_drawing:
                    cv2.line(canvas, (prev_x, prev_y), (x, y), drawing_color, brush_size)

                prev_x, prev_y = x, y
        else:
            if last_known_x is not None and last_known_y is not None:
                prev_x, prev_y = last_known_x, last_known_y

        # Combine frame with canvas
        combined = cv2.addWeighted(frame, 0.5, canvas, 0.5, 0)
        
        # Draw interface
        interface.draw(combined)

        # Show final result
        cv2.imshow('Air Canvas', combined)
         # Display the canvas
        cv2.imshow('Drawing App', canvas)
         # Exit when 'q' is pressed
        key = cv2.waitKey(1) & 0xFF
        if key == ord('q'):
            break

        key = cv2.waitKey(1) & 0xFF
        if key == ord('q'):
            break

except Exception as e:
    print(f"An error occurred: {e}")
finally:
    cap.release()
    cv2.destroyAllWindows()
    cv2.destroyAllWindows()