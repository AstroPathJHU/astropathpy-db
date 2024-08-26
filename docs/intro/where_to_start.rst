.. include:: ./../defs/external_refs.txt

.. _where_to_start:

======================================
Where to Start?
======================================

If you haven't requested access to the databases, head over to the 
|sciserver| website and create a new username and password. Detailed directions on
creating an account can be found on the |sciserver| website in their
`How to use SciServer <https://www.sciserver.org/support/how-to-use-sciserver/>`_ guide.
This guide also contains a ton of additional information and resources for understanding the
|sciserver|. Next, send that username and password to Benjamin Green (bgreen42@jhu.edu) to
request access to our data group. Details on data groups can also be found in the
`How to use SciServer <https://www.sciserver.org/support/how-to-use-sciserver/>`_ guide.

To start analyzing the |astropath| data, you can either create containter on
|sciserver| or install the package locally. Details on these two workflows
:ref:`setting_up_environments`. If you are familar with Python and want
to analyze data on your local computer or server, you might be able to skip these
sections and head to the :ref:`installation instructions<astropathdbpy_install>`.

.. note::
    
   We recommend using |conda| to create a virtual environment when working locally.
   The :ref:`local_environment` section contains a brief introduction to virtual
   environments.

Next, the :ref:`Schema<database schema>` details each table and their respective columns and is 
a great place for new users to familarize themselves with the |astropath| database schema. In
the future, the :ref:`Schema<database schema>` will also contain a dictionary of functions and stored
procedures installed in most if not all of the databases. 

Finally, the :ref:`examples_and_tutorials` section provide detailed examples querying the database
and accessing datasets.