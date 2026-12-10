.. include:: ../defs/external_refs.txt

.. _data_access_doc:

===========
Data Access
===========

The |sciserver| hosts the |astropath| databases and provides public access to them. The
|sciserver| is "a collaborative environment for server-side analysis with extremely large
datasets". Its `CasJobs` API queries the hosted databases from |python| or `R`, either on your
own computer or on a |sciserver| compute container. *astropathdb* builds on `CasJobs` to provide
an API specialized for querying the |astropath| databases.

Getting access
==============

Researchers can access the public datasets after registering an account and accepting the
applicable data use agreement:

#. Create a |sciserver| account on the |sciserver| website. Their
   `How to use SciServer <https://www.sciserver.org/support/how-to-use-sciserver/>`_ guide
   gives detailed directions and much more information about the |sciserver|.
#. Sign in to the |astropath| website with that |sciserver| account.
#. Accept the data use agreement there.

Then choose where to run your code: :ref:`setting_up_environments` compares
|sciserver_compute| with your own computer.

Available datasets
==================

Each public dataset is a separate database named ``<dataset>_<release>``. The
:ref:`available_datasets` table lists them with their tissue, imaging panel and data release.
