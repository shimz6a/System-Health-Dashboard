import tkinter as tk
from tkinter import ttk, messagebox
import psutil
import time
import threading
import platform
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib.figure import Figure
import datetime
import csv

class SystemHealthDashboard:
    def __init__(self, root):
        self.root = root
        self.root.title("Advanced System Health Dashboard")
        self.root.geometry("800x700")
        self.root.resizable(True, True)
        
        # Variables
        self.cpu_usage = tk.StringVar()
        self.ram_usage = tk.StringVar()
        self.disk_usage = tk.StringVar()
        self.net_stats = tk.StringVar()
        self.notification_var = tk.StringVar()
        
        # Alert thresholds (customizable)
        self.cpu_alert_threshold = 85
        self.ram_alert_threshold = 85
        self.disk_alert_threshold = 85
        
        # Track if alerts have been shown to avoid spamming
        self.cpu_alert_shown = False
        self.ram_alert_shown = False
        self.disk_alert_shown = False
        
        # Auto actions
        self.cpu_killer_enabled = tk.BooleanVar(value=False)
        self.cpu_killer_threshold = 95
        
        # History data
        self.history_data = {'cpu': [], 'ram': [], 'disk': [], 'time': []}
        self.max_history_points = 60
        
        # Setup styles
        self.setup_styles()
        
        # GUI Setup
        self.setup_ui()
        
        # Start monitoring thread
        self.stop_thread = False
        self.monitor_thread = threading.Thread(target=self.update_stats, daemon=True)
        self.monitor_thread.start()
        
        # Handle window close
        self.root.protocol("WM_DELETE_WINDOW", self.on_close)
    
    def setup_styles(self):
        self.style = ttk.Style()
        self.style.configure('green.Horizontal.TProgressbar', background='green')
        self.style.configure('yellow.Horizontal.TProgressbar', background='yellow')
        self.style.configure('red.Horizontal.TProgressbar', background='red')
        self.style.configure('info.TLabel', foreground='blue')
        self.style.configure('warning.TLabel', foreground='orange')
        self.style.configure('error.TLabel', foreground='red')
    
    def setup_ui(self):
        # Create notebook for tabs
        self.tab_control = ttk.Notebook(self.root)
        
        # Create tabs
        self.monitor_tab = ttk.Frame(self.tab_control)
        self.process_tab = ttk.Frame(self.tab_control)
        self.history_tab = ttk.Frame(self.tab_control)
        self.settings_tab = ttk.Frame(self.tab_control)
        
        self.tab_control.add(self.monitor_tab, text='Monitor')
        self.tab_control.add(self.process_tab, text='Processes')
        self.tab_control.add(self.history_tab, text='History')
        self.tab_control.add(self.settings_tab, text='Settings')
        self.tab_control.pack(expand=True, fill='both')
        
        # Setup each tab
        self.setup_monitor_tab()
        self.setup_process_tab()
        self.setup_history_tab()
        self.setup_settings_tab()
    
    def setup_monitor_tab(self):
        # Title
        title = ttk.Label(self.monitor_tab, text="System Health Monitor", font=('Helvetica', 16, 'bold'))
        title.pack(pady=10)
        
        # System Information
        self.setup_system_info()
        
        # Notification area
        self.notification_label = ttk.Label(
            self.monitor_tab, 
            textvariable=self.notification_var,
            style='info.TLabel',
            font=('Helvetica', 10, 'bold')
        )
        self.notification_label.pack(pady=5)
        
        # Threshold settings frame
        threshold_frame = ttk.LabelFrame(self.monitor_tab, text="Alert Thresholds (%)", padding=10)
        threshold_frame.pack(fill='x', padx=10, pady=5)
        
        # CPU Threshold
        ttk.Label(threshold_frame, text="CPU:").grid(row=0, column=0, padx=5)
        self.cpu_threshold_entry = ttk.Entry(threshold_frame, width=5)
        self.cpu_threshold_entry.insert(0, str(self.cpu_alert_threshold))
        self.cpu_threshold_entry.grid(row=0, column=1, padx=5)
        
        # RAM Threshold
        ttk.Label(threshold_frame, text="RAM:").grid(row=0, column=2, padx=5)
        self.ram_threshold_entry = ttk.Entry(threshold_frame, width=5)
        self.ram_threshold_entry.insert(0, str(self.ram_alert_threshold))
        self.ram_threshold_entry.grid(row=0, column=3, padx=5)
        
        # Disk Threshold
        ttk.Label(threshold_frame, text="Disk:").grid(row=0, column=4, padx=5)
        self.disk_threshold_entry = ttk.Entry(threshold_frame, width=5)
        self.disk_threshold_entry.insert(0, str(self.disk_alert_threshold))
        self.disk_threshold_entry.grid(row=0, column=5, padx=5)
        
        # Update Thresholds Button
        ttk.Button(threshold_frame, text="Update", command=self.update_thresholds).grid(row=0, column=6, padx=10)
        
        # CPU Usage
        cpu_frame = ttk.Frame(self.monitor_tab)
        cpu_frame.pack(fill='x', padx=20, pady=5)
        ttk.Label(cpu_frame, text="CPU Usage:").pack(side='left')
        ttk.Label(cpu_frame, textvariable=self.cpu_usage).pack(side='right')
        self.cpu_bar = ttk.Progressbar(self.monitor_tab, length=400, mode='determinate', style='green.Horizontal.TProgressbar')
        self.cpu_bar.pack(pady=5)
        
        # RAM Usage
        ram_frame = ttk.Frame(self.monitor_tab)
        ram_frame.pack(fill='x', padx=20, pady=5)
        ttk.Label(ram_frame, text="RAM Usage:").pack(side='left')
        ttk.Label(ram_frame, textvariable=self.ram_usage).pack(side='right')
        self.ram_bar = ttk.Progressbar(self.monitor_tab, length=400, mode='determinate', style='green.Horizontal.TProgressbar')
        self.ram_bar.pack(pady=5)
        
        # Disk Usage
        disk_frame = ttk.Frame(self.monitor_tab)
        disk_frame.pack(fill='x', padx=20, pady=5)
        ttk.Label(disk_frame, text="Disk Usage:").pack(side='left')
        ttk.Label(disk_frame, textvariable=self.disk_usage).pack(side='right')
        self.disk_bar = ttk.Progressbar(self.monitor_tab, length=400, mode='determinate', style='green.Horizontal.TProgressbar')
        self.disk_bar.pack(pady=5)
        
        # Network Stats
        ttk.Label(self.monitor_tab, text="Network Stats:", font=('Helvetica', 10, 'bold')).pack(pady=5)
        ttk.Label(self.monitor_tab, textvariable=self.net_stats, font=('Helvetica', 10)).pack()
        
        # Export buttons
        export_frame = ttk.Frame(self.monitor_tab)
        export_frame.pack(pady=10)
        ttk.Button(export_frame, text="Export to CSV", command=self.export_to_csv).pack(side='left', padx=5)
    
    def setup_system_info(self):
        info_frame = ttk.LabelFrame(self.monitor_tab, text="System Information", padding=10)
        info_frame.pack(fill='x', padx=10, pady=5)
        
        # CPU Info
        cpu_info = psutil.cpu_freq()
        ttk.Label(info_frame, text=f"CPU: {psutil.cpu_count()} cores @ {cpu_info.current/1000:.2f}GHz").grid(row=0, column=0, sticky='w')
        
        # RAM Info
        ram = psutil.virtual_memory()
        ttk.Label(info_frame, text=f"RAM: {ram.total/1024/1024/1024:.2f} GB").grid(row=1, column=0, sticky='w')
        
        # Disk Info
        disk = psutil.disk_usage('/')
        ttk.Label(info_frame, text=f"Disk: {disk.total/1024/1024/1024:.2f} GB").grid(row=2, column=0, sticky='w')
        
        # OS Info
        ttk.Label(info_frame, text=f"OS: {platform.system()} {platform.release()}").grid(row=0, column=1, sticky='w')
    
    def setup_process_tab(self):
        # Process list treeview
        self.process_tree = ttk.Treeview(self.process_tab, columns=('PID', 'Name', 'CPU%', 'Memory%'), selectmode='browse')
        self.process_tree.heading('#0', text='')
        self.process_tree.heading('PID', text='PID')
        self.process_tree.heading('Name', text='Name')
        self.process_tree.heading('CPU%', text='CPU%')
        self.process_tree.heading('Memory%', text='Memory%')
        
        self.process_tree.column('#0', width=0, stretch=tk.NO)
        self.process_tree.column('PID', width=80, anchor='center')
        self.process_tree.column('Name', width=200, anchor='w')
        self.process_tree.column('CPU%', width=80, anchor='center')
        self.process_tree.column('Memory%', width=80, anchor='center')
        
        self.process_tree.pack(fill='both', expand=True, padx=10, pady=10)
        
        # Process control buttons
        button_frame = ttk.Frame(self.process_tab)
        button_frame.pack(fill='x', padx=10, pady=5)
        
        ttk.Button(button_frame, text="Refresh", command=self.update_process_list).pack(side='left', padx=5)
        ttk.Button(button_frame, text="Kill Process", command=self.kill_selected_process).pack(side='left', padx=5)
        
        # Initial process list update
        self.update_process_list()
    
    def setup_history_tab(self):
        # Create matplotlib figure
        self.fig = Figure(figsize=(6, 4), dpi=100)
        self.ax = self.fig.add_subplot(111)
        self.ax.set_title('System Resource History')
        self.ax.set_xlabel('Time')
        self.ax.set_ylabel('Usage (%)')
        self.ax.grid(True)
        
        # Create canvas
        self.canvas = FigureCanvasTkAgg(self.fig, master=self.history_tab)
        self.canvas.get_tk_widget().pack(fill='both', expand=True, padx=10, pady=10)
        
        # History controls
        control_frame = ttk.Frame(self.history_tab)
        control_frame.pack(fill='x', padx=10, pady=5)
        
        ttk.Button(control_frame, text="Update Graph", command=self.update_history_graph).pack(side='left', padx=5)
    
    def setup_settings_tab(self):
        # Auto actions frame
        auto_frame = ttk.LabelFrame(self.settings_tab, text="Automatic Actions", padding=10)
        auto_frame.pack(fill='x', padx=10, pady=5)
        
        # CPU Killer
        ttk.Checkbutton(
            auto_frame, 
            text="Kill top CPU process when >", 
            variable=self.cpu_killer_enabled
        ).grid(row=0, column=0, sticky='w')
        
        self.cpu_killer_entry = ttk.Entry(auto_frame, width=5)
        self.cpu_killer_entry.insert(0, str(self.cpu_killer_threshold))
        self.cpu_killer_entry.grid(row=0, column=1, padx=5)
        
        ttk.Button(auto_frame, text="Apply", command=self.update_auto_actions).grid(row=0, column=2, padx=5)
        
        # Notification settings
        notif_frame = ttk.LabelFrame(self.settings_tab, text="Notification Settings", padding=10)
        notif_frame.pack(fill='x', padx=10, pady=5)
        
        ttk.Label(notif_frame, text="Notification duration (seconds):").grid(row=0, column=0)
        self.notif_duration_entry = ttk.Entry(notif_frame, width=5)
        self.notif_duration_entry.insert(0, "5")
        self.notif_duration_entry.grid(row=0, column=1)
    
    def update_thresholds(self):
        try:
            self.cpu_alert_threshold = int(self.cpu_threshold_entry.get())
            self.ram_alert_threshold = int(self.ram_threshold_entry.get())
            self.disk_alert_threshold = int(self.disk_threshold_entry.get())
            
            # Reset alert flags when thresholds change
            self.cpu_alert_shown = False
            self.ram_alert_shown = False
            self.disk_alert_shown = False
            
            self.show_notification("Thresholds updated successfully", "info")
        except ValueError:
            self.show_notification("Invalid threshold values", "error")
    
    def update_auto_actions(self):
        try:
            self.cpu_killer_threshold = int(self.cpu_killer_entry.get())
            self.show_notification("Auto actions updated", "info")
        except ValueError:
            self.show_notification("Invalid threshold value", "error")
    
    def show_notification(self, message, level='info'):
        self.notification_var.set(message)
        self.notification_label.config(style=f'{level}.TLabel')
        
        try:
            duration = int(self.notif_duration_entry.get()) * 1000
        except:
            duration = 5000
            
        self.root.after(duration, lambda: self.notification_var.set(''))
    
    def check_alerts(self, cpu_percent, ram_percent, disk_percent):
        # CPU Alert
        if cpu_percent >= self.cpu_alert_threshold:
            if not self.cpu_alert_shown:
                self.show_notification(f"High CPU usage: {cpu_percent}%", "warning")
                self.cpu_alert_shown = True
        else:
            self.cpu_alert_shown = False
            
        # RAM Alert
        if ram_percent >= self.ram_alert_threshold:
            if not self.ram_alert_shown:
                self.show_notification(f"High RAM usage: {ram_percent}%", "warning")
                self.ram_alert_shown = True
        else:
            self.ram_alert_shown = False
            
        # Disk Alert
        if disk_percent >= self.disk_alert_threshold:
            if not self.disk_alert_shown:
                self.show_notification(f"High Disk usage: {disk_percent}%", "warning")
                self.disk_alert_shown = True
        else:
            self.disk_alert_shown = False
        
        # Auto kill high CPU process
        if self.cpu_killer_enabled.get() and cpu_percent >= self.cpu_killer_threshold:
            self.kill_top_cpu_process()
    
    def kill_top_cpu_process(self):
        try:
            processes = []
            for proc in psutil.process_iter(['pid', 'name', 'cpu_percent']):
                try:
                    processes.append((proc.info['cpu_percent'], proc.info['pid'], proc.info['name']))
                except (psutil.NoSuchProcess, psutil.AccessDenied, psutil.ZombieProcess):
                    pass
            
            if processes:
                # Sort by CPU usage descending
                processes.sort(reverse=True, key=lambda x: x[0] if x[0] is not None else 0)
                top_pid = processes[0][1]
                top_name = processes[0][2]
                
                psutil.Process(top_pid).terminate()
                self.show_notification(f"Terminated high CPU process: {top_name} (PID: {top_pid})", "warning")
        except Exception as e:
            self.show_notification(f"Failed to kill process: {str(e)}", "error")
    
    def update_process_list(self):
        # Clear existing items
        for item in self.process_tree.get_children():
            self.process_tree.delete(item)
        
        # Get and display processes
        processes = []
        for proc in psutil.process_iter(['pid', 'name', 'cpu_percent', 'memory_percent']):
            try:
                processes.append((
                    proc.info['pid'],
                    proc.info['name'],
                    f"{proc.info['cpu_percent'] if proc.info['cpu_percent'] is not None else 0:.1f}",
                    f"{proc.info['memory_percent'] if proc.info['memory_percent'] is not None else 0:.1f}"
                ))
            except (psutil.NoSuchProcess, psutil.AccessDenied, psutil.ZombieProcess):
                continue
        
        # Sort by CPU usage descending
        processes.sort(key=lambda x: float(x[2]), reverse=True)
        
        # Add to treeview
        for proc in processes[:50]:  # Show top 50 processes
            self.process_tree.insert('', 'end', values=proc)
    
    def kill_selected_process(self):
        selected = self.process_tree.selection()
        if selected:
            item = self.process_tree.item(selected[0])
            pid = int(item['values'][0])
            name = item['values'][1]
            
            try:
                psutil.Process(pid).terminate()
                self.show_notification(f"Terminated process: {name} (PID: {pid})", "info")
                self.update_process_list()
            except Exception as e:
                self.show_notification(f"Failed to kill process: {str(e)}", "error")
    
    def update_history_graph(self):
        if not self.history_data['time']:
            return
        
        self.ax.clear()
        
        # Plot data
        self.ax.plot(self.history_data['time'], self.history_data['cpu'], label='CPU %')
        self.ax.plot(self.history_data['time'], self.history_data['ram'], label='RAM %')
        self.ax.plot(self.history_data['time'], self.history_data['disk'], label='Disk %')
        
        # Format graph
        self.ax.set_title('System Resource History')
        self.ax.set_xlabel('Time')
        self.ax.set_ylabel('Usage (%)')
        self.ax.legend()
        self.ax.grid(True)
        
        # Rotate x-axis labels for better readability
        for label in self.ax.get_xticklabels():
            label.set_rotation(45)
            label.set_ha('right')
        
        self.canvas.draw()
    
    def update_bars(self, cpu_percent, ram_percent, disk_percent):
        # CPU Bar
        self.cpu_bar['value'] = cpu_percent
        self.cpu_bar['style'] = 'red.Horizontal.TProgressbar' if cpu_percent >= self.cpu_alert_threshold else \
                               'yellow.Horizontal.TProgressbar' if cpu_percent >= self.cpu_alert_threshold-10 else \
                               'green.Horizontal.TProgressbar'
        
        # RAM Bar
        self.ram_bar['value'] = ram_percent
        self.ram_bar['style'] = 'red.Horizontal.TProgressbar' if ram_percent >= self.ram_alert_threshold else \
                               'yellow.Horizontal.TProgressbar' if ram_percent >= self.ram_alert_threshold-10 else \
                               'green.Horizontal.TProgressbar'
        
        # Disk Bar
        self.disk_bar['value'] = disk_percent
        self.disk_bar['style'] = 'red.Horizontal.TProgressbar' if disk_percent >= self.disk_alert_threshold else \
                                'yellow.Horizontal.TProgressbar' if disk_percent >= self.disk_alert_threshold-10 else \
                                'green.Horizontal.TProgressbar'
    
    def export_to_csv(self):
        filename = f"system_stats_{time.strftime('%Y%m%d_%H%M%S')}.csv"
        try:
            with open(filename, 'w', newline='') as f:
                writer = csv.writer(f)
                writer.writerow(["Timestamp", "CPU%", "RAM%", "Disk%"])
                for i in range(len(self.history_data['time'])):
                    writer.writerow([
                        self.history_data['time'][i],
                        self.history_data['cpu'][i],
                        self.history_data['ram'][i],
                        self.history_data['disk'][i]
                    ])
            self.show_notification(f"Data exported to {filename}", "info")
        except Exception as e:
            self.show_notification(f"Export failed: {str(e)}", "error")
    
    def update_stats(self):
        prev_net_sent = psutil.net_io_counters().bytes_sent
        prev_net_recv = psutil.net_io_counters().bytes_recv
        
        while not self.stop_thread:
            # Get current timestamp
            current_time = datetime.datetime.now().strftime("%H:%M:%S")
            
            # CPU
            cpu_percent = psutil.cpu_percent()
            self.cpu_usage.set(f"{cpu_percent}%")
            
            # RAM
            ram_percent = psutil.virtual_memory().percent
            self.ram_usage.set(f"{ram_percent}%")
            
            # Disk
            disk_percent = psutil.disk_usage('/').percent
            self.disk_usage.set(f"{disk_percent}%")
            
            # Network
            net_io = psutil.net_io_counters()
            net_sent = net_io.bytes_sent
            net_recv = net_io.bytes_recv
            sent_speed = (net_sent - prev_net_sent) / 1024  # KB/s
            recv_speed = (net_recv - prev_net_recv) / 1024  # KB/s
            self.net_stats.set(f"↑ {sent_speed:.2f} KB/s | ↓ {recv_speed:.2f} KB/s")
            prev_net_sent, prev_net_recv = net_sent, net_recv
            
            # Update progress bars with color coding
            self.root.after(0, lambda: self.update_bars(cpu_percent, ram_percent, disk_percent))
            
            # Update history data
            self.history_data['cpu'].append(cpu_percent)
            self.history_data['ram'].append(ram_percent)
            self.history_data['disk'].append(disk_percent)
            self.history_data['time'].append(current_time)
            
            # Keep only the most recent data points
            if len(self.history_data['time']) > self.max_history_points:
                for key in self.history_data:
                    self.history_data[key] = self.history_data[key][-self.max_history_points:]
            
            # Update history graph periodically
            if len(self.history_data['time']) % 5 == 0:  # Update graph every 5 data points
                self.root.after(0, self.update_history_graph)
            
            # Check for alerts
            self.root.after(0, lambda: self.check_alerts(cpu_percent, ram_percent, disk_percent))
            
            time.sleep(1)  # Update every 1 second
    
    def on_close(self):
        self.stop_thread = True
        self.root.destroy()

if __name__ == "__main__":
    root = tk.Tk()
    app = SystemHealthDashboard(root)
    root.mainloop()