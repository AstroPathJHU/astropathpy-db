.. include:: ./../defs/external_refs.txt

.. _creating_containers:

============================================================================
Getting Started with |sciserver_compute|
============================================================================

In addition to hosting large datasets the |sciserver| also hosts compute environments
to analyze these large datasets for academic use with |sciserver_compute|. |sciserver_compute|
is "application that allows users to easily create and run Jupyter Notebooks containing code and
instructions to analyze and process SciServer hosted data sets." More details about these compute
environments can be found in their
`documentation <https://www.sciserver.org/support/how-to-use-sciserver/#collapse-whatiscompute>`_.
Essentially, these compute environments are docker containers with a limited amount of storage and
computational resources that can be created from a provided set of images. Documentation on their
provided images can be found `here <https://www.sciserver.org/compute-images/>`_.

Simply put, this provides a cloud computing environment with some preinstalled software
(such as |jupyter| or R) so that you can jump right into accessing the datasets without having
to install anything on your computer.

To use one of these compute environments you can head directly to the |sciserver_compute|
page and click on *Create Container*. Alternatively, the |sciserver| provides some of examples
to help users get started in their
`Example Notebooks <https://www.sciserver.org/support/example-notebooks/>`_ section.
This will direct you to some more detailed steps on creating a container.

Before creating a container, please take a moment to note the information regarding 
file storage at the bottom of the |sciserver_compute| page. This make not make perfect
sense now, but will become important in the future. Essentially, you will have access to
a few different folders in the container but when and how long files will exist may
change over time. 

|sciserver_compute| with |astropath| Dataset Access
============================================================================

* Create a |sciserver| account and request access as described in :ref:`where_to_start`
* navigate to |sciserver_compute|
* Click on *Create Container*.
* Give the container a unique name and leave the *Domain* alone
* Use 'SciServer Essentials 2.0' as the *Compute Image*
* In *Data Volumes* select *BKI* or *MAGIC*
* Click *Create* in the lower right hand corner

To activate the container click on it's name in the drop down table of containers, this should
open a new window for the container.