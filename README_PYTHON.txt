================================================
 HOW TO INSTALL PYTHON ON WINDOWS
 For: KMS Simple Upload Server
================================================

------------------------------------------------
 STEP 1 — DOWNLOAD PYTHON
------------------------------------------------
1. Open this link in your browser:

   https://www.python.org/downloads/

2. Click the big yellow button:

   "Download Python 3.x.x"

   (Any 3.8 or newer is fine. The server works on 3.8 – 3.13+)


------------------------------------------------
 STEP 2 — INSTALL PYTHON  (IMPORTANT!)
------------------------------------------------
1. Double-click the downloaded file (python-3.x.x-amd64.exe)

2. ON THE FIRST SCREEN, at the bottom, TICK THIS BOX:

     [x] Add python.exe to PATH      <-- IMPORTANT!

   If you miss this, python will NOT work from Command Prompt.
   (If you missed it — see STEP 4 below.)

3. Click "Install Now"

4. Wait for it to finish. Click "Close".


------------------------------------------------
 STEP 3 — VERIFY
------------------------------------------------
1. Press the Windows key, type:  cmd
2. Open "Command Prompt"
3. Type this and press Enter:

     python --version

   You should see something like:

     Python 3.13.1

   If yes -> Python is installed and in PATH. DONE!
   Skip to STEP 5.


------------------------------------------------
 STEP 4 — IF "python" IS NOT RECOGNIZED
------------------------------------------------
This means "Add python.exe to PATH" was not ticked.
Two ways to fix it — pick one:

  OPTION A (automatic — recommended):
    1. Find your Python folder:
       - Start menu -> search "Python" -> right-click
         "Python 3.x" -> "Open file location"
       - In the folder that opens, click the address bar
         and copy the full path
         (e.g. C:\Python313  or
               C:\Users\YourName\AppData\Local\Programs\Python\Python313)
    2. Double-click fix_path.bat
    3. Paste the path at the top of fix_path.bat
       (the line: set "PYTHON_DIR=...")
    4. Save the file and run fix_path.bat again
    5. Close the Command Prompt and open a NEW one

  OPTION B (re-install):
    1. Run the Python installer again
    2. Choose "Modify"
    3. Tick "Add Python to environment variables"
    4. Click "Next" then "Install"


------------------------------------------------
 STEP 5 — RUN THE SERVER
------------------------------------------------
1. Put these files in ONE folder:
     server_KMS.py
     run.bat
     (optional) run_linux.sh

2. Double-click run.bat

3. Console shows your LAN IP, e.g.:

     http://192.168.1.15:8000

4. Open that URL on your phone's browser.
   Phone must be on the SAME Wi-Fi as the laptop.

5. To stop the server: press Ctrl+C in the
   console window, or just close it.


------------------------------------------------
 QUICK CHECKLIST
------------------------------------------------
  [x] Python installed from python.org
  [x] "Add python.exe to PATH" ticked during install
  [x] python --version  works in a NEW Command Prompt
  [x] run.bat and server_KMS.py in the same folder
  [x] Phone on the same Wi-Fi
  [x] Windows Firewall: click "Allow" when prompted

================================================
 Developed by: K.M.S Key Works — Tiruchirappalli
================================================