.. _intro for dummies:

============================================
Setting up Code Environment
============================================

The aim of this documentation is for someone without coding experience to get
started analyzing datasets. To that end this section details what you need to 
get started from scratch in the databases. We aren't able to envision all 
road blocks or issues so if something new comes up or you think additional 
documentation would be helpful in a certain area head over to the github page 
and open an `issue <https://github.com/AstroPathJHU/astropathpy-db/issues>`_. 

Setting up VSCode
======================================

To get started we recommend installing an IDE such as Visual Studio Code. 
An IDE is a software that helps programmers or data analysts write code 
efficiently. Here is a link to the install page for 
`VSCode <https://code.visualstudio.com/>`_. 

Once VSCode is downloaded and installed, head over to the python website and 
download and install that as well (`python install <https://www.python.org/downloads/>`_).

Next, open VSCode. It will start by asking you to configure the user interface display,
the defaults are usually fine in most cases. Once set up, it is important to install
a few extensions. On the left hand panel select the 'extensions' icon:

.. image:: ./../_figs/extension_marketplace_icon.png
   :alt: extensions

Search for and install the following extenstions:

- Python
- Jupyter
- Black Formatter
- Pylint

If you want to further help to configure the formatting extensions head 
to the `CONTRIBUTE` section of the github repo, these settings 
are usually unecessary unless you are writing a lot of code or want to
edit the *astropathdb* package. 


Opening a Juypter File
======================================

Next, open a new file by using 'File > New File...' on the menu bar, a window 
should open in the center of VSCode asking about the file type. Select 
'Juypter Notebook' to open a new Juypter notebook. You can then get started 
writing code in Juypter! There are a number of great tutorials on Juypter 
online, here is a link one on 
`dataquest <https://www.dataquest.io/blog/jupyter-notebook-tutorial/>`_. Since
we are in VSCode and running Juypter locally, we can skip the sections labeled 
'Installation' and 'Running Juypter'. At some point along the way of testing out 
the Juypter notebook, VSCode will pop up with a message to install .ipykernel. 
Make sure to say yes to installing, this package is needed to run Juypter locally.

What are packages and what is a 'pip install'?
============================================================================

Packages are code that other people have written to do stuff. 
Packages have been made in python to do just about anything you need, *astropathdb*
is an example of such a package. Part of programming is installing new packages, 
most publicly released packages have a been released onto PyPI. PyPI is a code 
repository that invokes standards on packages (like making sure no two packages
have the same name). 

As a user you can download and install packages from PyPI
using 'pip install [packagename]' in a terminal. To open a terminal go up to the 
menu bar and select 'Terminal > New Terminal'. A terminal will open on the bottom
of the screen, you should be able to install a package like 'numpy' using 
'pip install numpy'.

If this throws an error like 'pip not found' or 'not recognized as an internal
or external command', it likely means that pip is not
on the enviroment PATH. Typically, this is done when python is installed. To fix
this follow the directions in this link: 
`How To Fix 'Pip' Is Not Recognized As An Internal Or External Command <https://www.alphr.com/pip-is-not-recognized-as-an-internal-or-external-command/>_`.
