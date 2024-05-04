.. _create containers:

============================================================================
Getting Started with SciServer Containers
============================================================================

There are two ways to interact with the data. The first would be to use the SciServer
compute nodes, the second would be to interface with the database using this python 
package on a local computer or server. Directions for setting up the python package
are (:ref:`here<install py package>`)

To get started using the SciServer compute nodes head over to the *Compute* area of 
the SciServer. When there, please take a moment to note the information regarding 
file storage. This make not make perfect sense now, but will become important in the 
future. Next, create a container as follows:

* Click on *create container*.
* Give the container a unique name and leave the *Domain* alone
* Use 'SciServer Essentials 2.0' as the *Compute Image*
* Be sure to add the *AstroPathDocumentation* User volume to the new container so that you can access the tutorials
* Click *Create* in the lower right hand corner

To activate the container click on it's name in the drop down table of containers. 
Now that you are in, navigate to Storage/bki/AstroPathDocumentation and open the 
*AstroPathIntro.ipynb*. This links to an older version of the documenation that may
be helpful for getting started but will soon be removed and replaced by further 
documentation here. 