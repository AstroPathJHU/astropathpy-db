#!/usr/bin/python
import os

os.system("git clone https://github.com/sciserver/SciScript-Python.git")
os.chdir("../SciScript-Python/py3")
os.system("py setup.py install")
os.chdir("../../..")
os.system("rm -f ../SciScript-Python")