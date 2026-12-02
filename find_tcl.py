"""Prints Python's Tcl library folder (line 1) and Tk library folder (line 2), for build_exe.bat (Nuitka needs them)."""
import tkinter

root = tkinter.Tk()
root.withdraw()
print(root.tk.eval("info library"))
print(root.tk.eval("set tk_library"))
root.destroy()
