.. include:: ../defs/external_refs.txt

.. _sciserver_doc:
.. _setting_up_environments:

====================
Working on SciServer
====================

What is SciServer?
==================

The |sciserver| hosts the |astropath| databases and many other large scientific datasets, and
gives you free computing to analyze them. Its `CasJobs` service runs SQL queries on the hosted
databases. *astropathdb* builds on `CasJobs` with an API made for the |astropath| databases.

|sciserver_compute| runs your code in *containers*: cloud machines built from
`images <https://www.sciserver.org/compute-images/>`_ that come with |python|, |jupyter|, R and
other software. Each container has limited storage and computing power. The
`SciServer Compute documentation <https://www.sciserver.org/support/how-to-use-sciserver/#collapse-whatiscompute>`_
has the details.

Your container
==============

The |astropath_login| link opens your container in |sciserver_compute| v3.0 (beta). The
container has *astropathdb* installed and opens in the |astropath| data volume. It already
holds your |sciserver| session, so :class:`~.AstroDB` needs no credentials:

.. code-block:: python

    from astropathdb import AstroDB

    astrodb = AstroDB(database="apmifwsi002_DR3")

To get back to your container, open the |astropath_login| link again.

Where your files live
=====================

Your container has a few folders, and each keeps files for a different length of time. Before
you save anything you want to keep, read the file storage section at the bottom of the
|sciserver_compute| page. These rules can change.

.. _creating_containers:

Creating your own container
===========================

You don't need this to get started. Create your own container for a different image, more data
volumes, or a separate environment for another project. This route runs on
|sciserver_compute| (v2):

#. Open |sciserver_compute| and click *Create Container*.
#. Choose the |astropath| image as the *Compute Image*.
#. Add the |astropath| data volume.
#. Click *Create*.

The |astropath| image has *astropathdb* installed. To reopen the container, click its name in
the container table on the |sciserver_compute| tab.

Fuller steps are coming soon. Until then, `How to use SciServer
<https://www.sciserver.org/support/how-to-use-sciserver/>`__ explains how to create containers.

Getting help
============

- `How to use SciServer <https://www.sciserver.org/support/how-to-use-sciserver/>`_ covers
  accounts, Compute, storage and `CasJobs`.
- `Example Notebooks <https://www.sciserver.org/support/example-notebooks/>`_ walk through
  common |sciserver| tasks, including creating containers.
- :doc:`../helpful_resources` lists more help with |sciserver|, `CasJobs`, SQL and |jupyter|.
