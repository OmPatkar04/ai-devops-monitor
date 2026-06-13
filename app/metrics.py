# ============================================
# System Metrics Collector
# Collects real-time CPU, Memory, Disk, Network
# ============================================

import psutil
import platform
from datetime import datetime


def get_cpu_metrics():
    """Get detailed CPU metrics"""
    cpu_percent = psutil.cpu_percent(interval=1)
    cpu_count = psutil.cpu_count()
    cpu_freq = psutil.cpu_freq()
    
    # Top 5 CPU consuming processes
    processes = []
    for proc in psutil.process_iter(['pid', 'name', 'cpu_percent']):
        try:
            if proc.info['cpu_percent'] > 0:
                processes.append(proc.info)
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            pass
    
    top_processes = sorted(
        processes, 
        key=lambda x: x['cpu_percent'], 
        reverse=True
    )[:5]

    return {
        "percent": cpu_percent,
        "count": cpu_count,
        "frequency": round(cpu_freq.current, 2) if cpu_freq else 0,
        "status": get_status(cpu_percent, 75, 90),
        "top_processes": top_processes
    }


def get_memory_metrics():
    """Get detailed memory metrics"""
    mem = psutil.virtual_memory()
    swap = psutil.swap_memory()

    return {
        "total": round(mem.total / (1024**3), 2),
        "used": round(mem.used / (1024**3), 2),
        "free": round(mem.available / (1024**3), 2),
        "percent": mem.percent,
        "swap_total": round(swap.total / (1024**3), 2),
        "swap_used": round(swap.used / (1024**3), 2),
        "swap_percent": swap.percent,
        "status": get_status(mem.percent, 80, 90)
    }


def get_disk_metrics():
    """Get disk usage metrics"""
    disks = []
    for partition in psutil.disk_partitions():
        try:
            usage = psutil.disk_usage(partition.mountpoint)
            disks.append({
                "device": partition.device,
                "mountpoint": partition.mountpoint,
                "total": round(usage.total / (1024**3), 2),
                "used": round(usage.used / (1024**3), 2),
                "free": round(usage.free / (1024**3), 2),
                "percent": usage.percent,
                "status": get_status(usage.percent, 85, 95)
            })
        except (PermissionError, OSError):
            pass

    # Disk IO
    disk_io = psutil.disk_io_counters()
    return {
        "disks": disks,
        "read_bytes": round(disk_io.read_bytes / (1024**2), 2) if disk_io else 0,
        "write_bytes": round(disk_io.write_bytes / (1024**2), 2) if disk_io else 0
    }


def get_network_metrics():
    """Get network metrics"""
    net_io = psutil.net_io_counters()
    
    return {
        "bytes_sent": round(net_io.bytes_sent / (1024**2), 2),
        "bytes_recv": round(net_io.bytes_recv / (1024**2), 2),
        "packets_sent": net_io.packets_sent,
        "packets_recv": net_io.packets_recv,
        "status": "healthy"
    }


def get_system_info():
    """Get basic system information"""
    boot_time = datetime.fromtimestamp(psutil.boot_time())
    uptime = datetime.now() - boot_time
    hours = int(uptime.total_seconds() // 3600)
    minutes = int((uptime.total_seconds() % 3600) // 60)

    return {
        "hostname": platform.node(),
        "os": f"{platform.system()} {platform.release()}",
        "python_version": platform.python_version(),
        "uptime": f"{hours}h {minutes}m",
        "boot_time": boot_time.strftime("%Y-%m-%d %H:%M:%S"),
        "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    }


def get_all_metrics():
    """Get all system metrics at once"""
    return {
        "system": get_system_info(),
        "cpu": get_cpu_metrics(),
        "memory": get_memory_metrics(),
        "disk": get_disk_metrics(),
        "network": get_network_metrics(),
        "alerts": generate_alerts()
    }


def generate_alerts():
    """Generate alerts based on thresholds"""
    alerts = []
    
    cpu = psutil.cpu_percent(interval=0.1)
    mem = psutil.virtual_memory().percent
    
    if cpu > 90:
        alerts.append({
            "level": "critical",
            "message": f"CPU usage critical: {cpu}%",
            "metric": "cpu"
        })
    elif cpu > 75:
        alerts.append({
            "level": "warning",
            "message": f"CPU usage high: {cpu}%",
            "metric": "cpu"
        })

    if mem > 90:
        alerts.append({
            "level": "critical",
            "message": f"Memory usage critical: {mem}%",
            "metric": "memory"
        })
    elif mem > 80:
        alerts.append({
            "level": "warning",
            "message": f"Memory usage high: {mem}%",
            "metric": "memory"
        })

    for partition in psutil.disk_partitions():
        try:
            usage = psutil.disk_usage(partition.mountpoint)
            if usage.percent > 95:
                alerts.append({
                    "level": "critical",
                    "message": f"Disk {partition.mountpoint} critical: {usage.percent}%",
                    "metric": "disk"
                })
            elif usage.percent > 85:
                alerts.append({
                    "level": "warning",
                    "message": f"Disk {partition.mountpoint} high: {usage.percent}%",
                    "metric": "disk"
                })
        except (PermissionError, OSError):
            pass

    return alerts


def get_status(value, warning_threshold, critical_threshold):
    """Get status based on value and thresholds"""
    if value >= critical_threshold:
        return "critical"
    elif value >= warning_threshold:
        return "warning"
    return "healthy"