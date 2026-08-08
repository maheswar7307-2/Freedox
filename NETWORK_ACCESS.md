# EduTrack — Network Access Guide

> **⚠️ WARNING:** This setup is for **local development / college hackathon use only**.
> Do NOT expose the Flask development server to the public internet.
> Do NOT set up port forwarding on your router.

---

## How It Works

```
Other Laptop (Browser)
        ↓
   Same Wi-Fi Network
        ↓
Host Laptop IP : 5000
        ↓
     Flask Server
        ↓
   SQLite Database
```

All laptops connect to the **same Flask server** and **same database** running on the host laptop.

---

## Step-by-Step Instructions

### STEP 1: Open a Terminal in the Project Folder

Open **Command Prompt** or **PowerShell** and navigate to the project folder:

```
cd "D:\Freedox Hackathon"
```

### STEP 2: Start the Flask Server

```
python app.py
```

You will see output like this:

```
======================================================
  EduTrack Academic Result Management System
======================================================

  Local:     http://127.0.0.1:5000
  Network:   http://192.168.1.5:5000

  Other devices on the same Wi-Fi can open:
  http://192.168.1.5:5000

======================================================
```

**The "Network" URL is the one other laptops need to use.**

### STEP 3: Find Your IP Address (if needed)

If you need to double-check your IP, open a **separate** Command Prompt and run:

```
ipconfig
```

Look for your **Wi-Fi adapter** section:

```
Wireless LAN adapter Wi-Fi:

   IPv4 Address. . . . . . . . . . . : 192.168.1.5
```

The `192.168.1.5` part is your local IP address. It may be different on your network.

### STEP 4: Connect Other Laptops to the Same Wi-Fi

Make sure the other laptops are connected to the **exact same Wi-Fi network** as your host laptop.

### STEP 5: Open the Website on Another Laptop

On the other laptop, open **Chrome** (or any browser) and type:

```
http://192.168.1.5:5000
```

Replace `192.168.1.5` with the actual IP address shown in STEP 2.

### STEP 6: Use the Website

The other laptop can now use **all features** — Dashboard, Students, Courses, Enrollments, Assessments, Results, Reports — everything works because it connects to the same server and database on your host laptop.

---

## Troubleshooting: Windows Firewall

### If other laptops CANNOT connect:

**Option A: Allow when prompted**

When you first run `python app.py`, Windows may show a firewall popup:
- ✅ Check **"Private networks"**
- ❌ Uncheck **"Public networks"**
- Click **"Allow access"**

**Option B: Manually create a firewall rule**

If you missed the popup or it didn't appear:

1. Press **Win + S** and search for **"Windows Defender Firewall"**
2. Click **"Advanced settings"** on the left
3. Click **"Inbound Rules"** on the left
4. Click **"New Rule..."** on the right
5. Select **"Port"** → click Next
6. Select **"TCP"** and enter **5000** in "Specific local ports" → click Next
7. Select **"Allow the connection"** → click Next
8. Check **"Private"** only (uncheck Domain and Public) → click Next
9. Name it **"EduTrack Flask Server"** → click Finish

Now other laptops should be able to connect.

### ❌ Do NOT:
- Do NOT disable Windows Firewall entirely
- Do NOT allow access on "Public" networks
- Do NOT set up port forwarding on your router

---

## Common Issues

| Problem | Solution |
|---------|----------|
| Other laptop sees "Connection refused" | Check Windows Firewall (see above) |
| Other laptop sees "Connection timed out" | Not on the same Wi-Fi network |
| Website works but data is different | This should not happen — all laptops use the same database |
| IP address changed | Your router may assign a new IP. Re-run `python app.py` to see the new Network URL |
| "Address already in use" error | Another instance of Flask is already running. Close it first, or use a different port |

---

## Security Notes

- This setup is **only for local network use** (college lab, hackathon, etc.)
- The Flask development server is **not suitable for production**
- SQLite is a file-based database — it handles moderate concurrent reads but is not designed for heavy multi-user write loads
- For a production deployment, use a proper WSGI server (like Gunicorn) and a production database (like PostgreSQL)
