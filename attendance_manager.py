import cv2
import csv
import os
from datetime import datetime
import time

class AttendanceManager:
    def __init__(self, log_dir="attendance_logs"):
        self.log_dir = log_dir
        if not os.path.exists(self.log_dir):
            os.makedirs(self.log_dir)
            
        self.today_str = datetime.now().strftime("%Y-%m-%d")
        self.attendance_file = os.path.join(self.log_dir, f"attendance_{self.today_str}.csv")
        self.movement_file = os.path.join(self.log_dir, f"movements_{self.today_str}.csv")
        
        # Tracking state: {name: {'last_x': int, 'last_seen': timestamp, 'direction': str}}
        self.trackers = {}
        
        # Stats: {name: {'in_time': str, 'out_time': str, 'count': int, 'status': str}}
        self.daily_stats = {}
        
        self.load_today_stats()
        
        # Line configuration (Dynamic based on frame width, set defaults)
        self.line_x = 0
        self.buffer = 50 # Zone around line to prevent jitter
        
    def load_today_stats(self):
        """Loads existing attendance for the day if restarting application."""
        if os.path.exists(self.attendance_file):
            try:
                with open(self.attendance_file, 'r') as f:
                    reader = csv.DictReader(f)
                    for row in reader:
                        self.daily_stats[row['Name']] = {
                            'in_time': row['Time_In'],
                            'out_time': row['Time_Out'],
                            'count': int(row['Pass_Count']),
                            'status': row['Status']
                        }
            except Exception as e:
                print(f"Error loading stats: {e}")

    def save_daily_stats(self):
        """Saves current daily stats to CSV."""
        with open(self.attendance_file, 'w', newline='') as f:
            fieldnames = ['Name', 'Time_In', 'Time_Out', 'Pass_Count', 'Status']
            writer = csv.DictWriter(f, fieldnames=fieldnames)
            writer.writeheader()
            for name, data in self.daily_stats.items():
                writer.writerow({
                    'Name': name,
                    'Time_In': data['in_time'],
                    'Time_Out': data['out_time'],
                    'Pass_Count': data['count'],
                    'Status': data['status']
                })

    def log_movement(self, name, direction, timestamp):
        """Logs individual movements (IN/OUT)."""
        new_file = not os.path.exists(self.movement_file)
        with open(self.movement_file, 'a', newline='') as f:
            writer = csv.writer(f)
            if new_file: writer.writerow(['Time', 'Name', 'Direction'])
            writer.writerow([timestamp, name, direction])

    def track(self, name, bbox, frame_width):
        """
        Updates tracker for a person.
        Returns: event_message (str or None)
        """
        if name == "Unknown": return None
        
        x, y, w, h = bbox
        cx = x + w // 2
        
        self.line_x = frame_width // 2
        now = datetime.now()
        timestamp = now.strftime("%H:%M:%S")
        
        msg = None
        
        # Initialize stats for new person
        if name not in self.daily_stats:
            self.daily_stats[name] = {
                'in_time': timestamp, 
                'out_time': timestamp, 
                'count': 0, 
                'status': "Present"
            }
            # Creating record essentially means "First Seen"
            self.save_daily_stats()
        
        # Update trackers
        if name not in self.trackers:
            self.trackers[name] = {'last_x': cx, 'last_seen': time.time()}
        else:
            last_x = self.trackers[name]['last_x']
            # Update last known position
            self.trackers[name]['last_x'] = cx
            self.trackers[name]['last_seen'] = time.time()
            
            # Check Crossing
            # Direction Logic: Left -> Right = IN, Right -> Left = OUT
            # L->R: last_x < line and cx > line
            # R->L: last_x > line and cx < line
            
            # Use buffer to avoid flickering
            # L->R
            if last_x < (self.line_x - self.buffer) and cx > (self.line_x + self.buffer):
                direction = "IN"
                self.daily_stats[name]['count'] += 1
                self.daily_stats[name]['status'] = "Inside"
                self.daily_stats[name]['out_time'] = timestamp # Update last seen as well
                self.log_movement(name, direction, timestamp)
                self.save_daily_stats()
                msg = f"{name} entered!"
                
            # R->L
            elif last_x > (self.line_x + self.buffer) and cx < (self.line_x - self.buffer):
                direction = "OUT"
                self.daily_stats[name]['count'] += 1
                self.daily_stats[name]['status'] = "Outside"
                self.daily_stats[name]['out_time'] = timestamp
                self.log_movement(name, direction, timestamp)
                self.save_daily_stats()
                msg = f"{name} left!"
        
        # Always update "Last Seen" (Time Out) for attendance duration purposes?
        # Usually Attendance "Time Out" is the *last* valid sighting.
        self.daily_stats[name]['out_time'] = timestamp
        # Optimization: Don't save CSV on every frame, only on events or periodically?
        # For safety, I'll save on every update for now, or maybe just on events.
        # But 'out_time' changes every second. Let's only save 'out_time' if it changed by > 1 min?
        # For now, let's just save on events (Crossing) + init.
        # But if they just sit there, Time Out won't update until they leave?
        # Let's update in memory, and save periodically?
        
        return msg

    def draw_ui(self, img):
        """Draws the line and stats on the image."""
        h, w, _ = img.shape
        self.line_x = w // 2
        
        # Draw Line
        cv2.line(img, (self.line_x, 0), (self.line_x, h), (0, 255, 255), 2)
        cv2.putText(img, "OUT", (self.line_x - 60, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 0, 255), 2)
        cv2.putText(img, "IN", (self.line_x + 20, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)
        
        # Draw Stats Overlay (Bottom Right?)
        # Or just return stats to be drawn by main dashboard
        return img
