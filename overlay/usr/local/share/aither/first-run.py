#!/usr/bin/env python3
"""Aither OS first-run region, Aither Account, and local-user setup."""
import json, os, pathlib, re, subprocess, tkinter as tk
from tkinter import ttk, messagebox

APP="Aither OS";ZONE_TAB=pathlib.Path("/usr/share/zoneinfo/zone.tab")
ISO_JSON=pathlib.Path("/usr/share/iso-codes/json/iso_3166-1.json")
MARKER=pathlib.Path.home()/".config/aither/first-run-complete"
BG="#f7f5ff";FG="#211a35";PURPLE="#7654d6"

def load_regions():
 names={};zones={}
 try:
  data=json.loads(ISO_JSON.read_text(encoding="utf-8"))
  for item in data.get("3166-1",[]):
   code=item.get("alpha_2");name=item.get("name")
   if code and name:names[code]=name
 except (OSError,ValueError,TypeError):pass
 try:
  for line in ZONE_TAB.read_text(encoding="utf-8").splitlines():
   if not line or line.startswith("#"):continue
   fields=line.split("\t")
   if len(fields)>=3:
    for code in fields[0].split(","):zones.setdefault(code,[]).append(fields[2].strip())
 except OSError:pass
 return sorted(((names.get(c,c),c) for c in zones),key=lambda x:x[0].casefold()),zones

def main():
 if MARKER.exists():return
 countries,zones=load_regions()
 if not countries:messagebox.showerror(APP,"Country and time-zone data is missing. Install iso-codes and tzdata first.");return
 root=tk.Tk();root.title("Welcome to Aither OS");root.geometry("760x650");root.minsize(620,580);root.attributes("-fullscreen",True);root.configure(bg=BG);root.option_add("*Font",("Inter",11))
 shell=tk.Frame(root,bg=BG,padx=48,pady=28);shell.pack(fill="both",expand=True)
 tk.Label(shell,text="A",fg="white",bg=PURPLE,font=("Inter",23,"bold"),width=2,pady=5).pack(anchor="w")
 heading=tk.Label(shell,text="Welcome to Aither OS",fg=FG,bg=BG,font=("Inter",24,"bold"));heading.pack(anchor="w",pady=(10,3))
 subtitle=tk.Label(shell,text="Let's get your computer ready.",fg="#625b72",bg=BG,font=("Inter",11));subtitle.pack(anchor="w",pady=(0,18))
 body=tk.Frame(shell,bg=BG);body.pack(fill="both",expand=True)
 footer=tk.Frame(shell,bg=BG);footer.pack(fill="x",pady=(12,0))
 status=tk.Label(shell,text="",fg="#a32c2c",bg=BG,font=("Inter",9),wraplength=650,justify="left");status.pack(anchor="w",pady=(7,0))
 def prevent_close():status.config(text="Setup is required before this computer can be used. Finish the steps here to continue.")
 root.protocol("WM_DELETE_WINDOW",prevent_close)
 root.bind("<Escape>",lambda _event:"break")
 country_codes={name:code for name,code in countries}
 def label(parent,text):tk.Label(parent,text=text,fg=FG,bg=BG,font=("Inter",10,"bold")).pack(anchor="w")
 def combo(parent,values):
  c=ttk.Combobox(parent,values=values,state="normal",font=("Inter",12))
  all_values=list(values)
  def filter_values(_=None):
   typed=c.get().casefold();c.configure(values=[v for v in all_values if typed in v.casefold()] if typed else all_values)
  c.bind("<KeyRelease>",filter_values);return c
 welcome=tk.Frame(body,bg=BG)
 region=tk.Frame(body,bg=BG)
 account=tk.Frame(body,bg=BG)
 def show(frame):
  for child in body.winfo_children():child.pack_forget()
  frame.pack(fill="both",expand=True)
  status.config(text="")
 def welcome_page():
  for w in footer.winfo_children():w.destroy()
  heading.config(text="Welcome to Aither OS")
  subtitle.config(text="A fresh start for this computer. Let's get everything ready.")
  for child in welcome.winfo_children():child.destroy()
  card=tk.Frame(welcome,bg="white",highlightthickness=1,highlightbackground="#e8e1f2",padx=34,pady=30)
  card.pack(fill="both",expand=True,padx=18,pady=12)
  tk.Label(card,text="A",fg="white",bg=PURPLE,font=("Inter",28,"bold"),width=2,pady=7).pack(anchor="w")
  tk.Label(card,text="Make this computer yours",fg=FG,bg="white",font=("Inter",22,"bold")).pack(anchor="w",pady=(20,5))
  tk.Label(card,text="Aither OS will help you set your region, connect your Aither Account, and create a private sign-in for this computer.",fg="#625b72",bg="white",font=("Inter",11),wraplength=590,justify="left").pack(anchor="w",pady=(0,22))
  steps=tk.Frame(card,bg="white")
  steps.pack(fill="x",pady=(0,18))
  for number,title,detail in [
   ("01","Choose your region","Set your country and time zone."),
   ("02","Connect your Aither Account","Verify your account with a secure QR code."),
   ("03","Create your sign-in","Choose a PIN or password for this computer."),
  ]:
   item=tk.Frame(steps,bg="#f7f4fc",padx=13,pady=11)
   item.pack(fill="x",pady=5)
   tk.Label(item,text=number,fg=PURPLE,bg="#f7f4fc",font=("Inter",11,"bold"),width=4).pack(side="left")
   words=tk.Frame(item,bg="#f7f4fc")
   words.pack(side="left",fill="x",expand=True)
   tk.Label(words,text=title,fg=FG,bg="#f7f4fc",font=("Inter",10,"bold")).pack(anchor="w")
   tk.Label(words,text=detail,fg="#756e83",bg="#f7f4fc",font=("Inter",9)).pack(anchor="w")
  tk.Label(card,text="Your files and settings stay in your own local account.",fg="#756e83",bg="white",font=("Inter",9)).pack(anchor="w",pady=(4,0))
  tk.Button(footer,text="Get started",command=region_page,bg=PURPLE,fg="white",relief="flat",font=("Inter",11,"bold"),padx=28,pady=11).pack(side="right")
  show(welcome)
 def region_page():
  for child in region.winfo_children():child.destroy()
  for w in footer.winfo_children():w.destroy()
  heading.config(text="Set your region");subtitle.config(text="Choose your country and time zone.")
  label(region,"Country");country=combo(region,[n for n,_ in countries]);country.pack(fill="x",ipady=7,pady=(6,16))
  label(region,"Time zone");zone=combo(region,[]);zone.pack(fill="x",ipady=7,pady=(6,8))
  tk.Label(region,text="You can search by typing a country or time zone.",fg="#756e83",bg=BG,font=("Inter",9)).pack(anchor="w")
  def update(_=None):
   code=country_codes.get(country.get());available=sorted(zones.get(code,[])) if code else []
   zone.configure(values=available)
   if available:zone.set(available[0])
  country.bind("<<ComboboxSelected>>",update);country.set("United States" if "United States" in country_codes else countries[0][0]);update()
  def continue_region():
   code=country_codes.get(country.get());selected=zone.get().strip()
   if not code or selected not in zones.get(code,[]):status.config(text="Choose a valid country and time zone.");return
   try:
    result=subprocess.run(["pkexec","/bin/bash","/usr/local/sbin/aither-apply-region",code,selected],capture_output=True,text=True,timeout=90)
    if result.returncode:status.config(text=(result.stderr or result.stdout or "Could not save region.").strip()[-300:]);return
   except Exception as exc:status.config(text=str(exc));return
   account_page()
  tk.Button(footer,text="Continue",command=continue_region,bg=PURPLE,fg="white",relief="flat",font=("Inter",11,"bold"),padx=24,pady=10).pack(side="right")
  show(region)
 def account_page():
  for w in footer.winfo_children():w.destroy()
  heading.config(text="Create your account");subtitle.config(text="Connect your Aither Account, then create this computer's local sign-in.")
  for w in account.winfo_children():w.destroy()
  label(account,"Full name");full=tk.Entry(account,font=("Inter",12),relief="flat",bg="white",fg=FG);full.pack(fill="x",ipady=8,pady=(5,11))
  label(account,"Username");username=tk.Entry(account,font=("Inter",12),relief="flat",bg="white",fg=FG);username.pack(fill="x",ipady=8,pady=(5,11))
  tk.Label(account,text="Letters, numbers, underscores and hyphens. Must start with a letter.",fg="#756e83",bg=BG,font=("Inter",9)).pack(anchor="w",pady=(0,10))
  label(account,"Local sign-in method")
  method=tk.StringVar(value="pin")
  choice=tk.Frame(account,bg=BG);choice.pack(anchor="w",pady=4)
  tk.Radiobutton(choice,text="PIN (6–12 digits)",variable=method,value="pin",bg=BG,fg=FG,selectcolor="#eee8ff").pack(side="left",padx=(0,16))
  tk.Radiobutton(choice,text="Password",variable=method,value="password",bg=BG,fg=FG,selectcolor="#eee8ff").pack(side="left")
  label(account,"PIN or password");credential=tk.Entry(account,show="●",font=("Inter",12),relief="flat",bg="white",fg=FG);credential.pack(fill="x",ipady=8,pady=(5,10))
  label(account,"Confirm PIN or password");confirm=tk.Entry(account,show="●",font=("Inter",12),relief="flat",bg="white",fg=FG);confirm.pack(fill="x",ipady=8,pady=(5,10))
  identity={"user":None}
  connect=tk.Button(account,text="Connect Aither Account with QR",bg="#eee8ff",fg=PURPLE,relief="flat",font=("Inter",10,"bold"),padx=15,pady=9)
  connect.pack(anchor="w",pady=(4,7))
  connected=tk.Label(account,text="Not connected",bg=BG,fg="#8a8298",font=("Inter",9));connected.pack(anchor="w")
  def do_connect():
   connect.config(state="disabled");status.config(text="Opening secure QR sign-in…")
   try:
    result=subprocess.run(["/usr/bin/python3","/usr/local/bin/aither-device-pair"],capture_output=True,text=True,timeout=360)
    if result.returncode:raise RuntimeError((result.stderr or "QR sign-in was cancelled or expired.").strip()[-250:])
    user=json.loads(result.stdout.strip().splitlines()[-1]);identity["user"]=user
    connected.config(text="Connected: "+(user.get("email") or user.get("display_name") or "Aither Account"),fg="#26734d")
    status.config(text="Aither Account verified. Finish creating your local account.")
   except Exception as exc:status.config(text=str(exc),fg="#a32c2c")
   finally:connect.config(state="normal")
  connect.config(command=do_connect)
  def create():
   name=full.get().strip();user=username.get().strip();secret=credential.get();again=confirm.get()
   if not name:status.config(text="Enter your full name.");return
   if not re.fullmatch(r"[a-z_][a-z0-9_-]{0,31}",user):status.config(text="Enter a valid username (lowercase letters, numbers, _ or -).");return
   if not identity["user"]:status.config(text="Connect your Aither Account using the QR code first.");return
   if secret!=again:status.config(text="The PIN or password entries do not match.");return
   if method.get()=="pin" and not re.fullmatch(r"\d{6,12}",secret):status.config(text="Your PIN must contain 6–12 digits.");return
   if method.get()=="password" and (len(secret)<8 or "\n" in secret or ":" in secret):status.config(text="Use a password with at least 8 characters.");return
   payload={"full_name":name,"username":user,"credential":secret,"method":method.get(),"aither_user_id":identity["user"].get("id"),"aither_email":identity["user"].get("email")}
   try:
    result=subprocess.run(["pkexec","/usr/bin/python3","/usr/local/sbin/aither-create-account"],input=json.dumps(payload),capture_output=True,text=True,timeout=90)
    if result.returncode:status.config(text=(result.stderr or result.stdout or "Could not create account.").strip()[-300:]);return
    MARKER.parent.mkdir(parents=True,exist_ok=True);MARKER.write_text("complete\n",encoding="utf-8")
    for w in account.winfo_children():w.pack_forget()
    heading.config(text="You're all set!");subtitle.config(text="Your Aither Account is connected and your local account is ready.")
    tk.Label(account,text="Restart to sign in as "+user+". Your notes and files will be saved in your home folder.",bg=BG,fg=FG,wraplength=600,justify="left").pack(anchor="w",pady=20)
    tk.Button(footer,text="Restart and sign in",command=lambda:subprocess.Popen(["pkexec","/sbin/reboot"]),bg=PURPLE,fg="white",relief="flat",font=("Inter",11,"bold"),padx=24,pady=10).pack(side="right")
    show(account);status.config(text="Account created successfully.",fg="#26734d")
   except Exception as exc:status.config(text=str(exc))
  tk.Button(footer,text="Create account",command=create,bg=PURPLE,fg="white",relief="flat",font=("Inter",11,"bold"),padx=24,pady=10).pack(side="right")
  tk.Button(footer,text="Back",command=region_page,bg="#eee8ff",fg=PURPLE,relief="flat",font=("Inter",10),padx=18,pady=10).pack(side="left")
  show(account)
 welcome_page();root.mainloop()
if __name__=="__main__":main()
