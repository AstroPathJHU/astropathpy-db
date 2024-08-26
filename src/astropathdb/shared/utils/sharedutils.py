"""
Shared utility classes for the package
"""

import re


class ClassUtils:
    """
    useful functions to help manage classes
    """

    def __init__(self, cl=None, classname=None):
        #
        self.cl = cl
        #
        if classname is not None:
            self.classname = classname
        else:
            self.classname = self.get_classname()

    def get_classname(self):
        """
        get the name of a class as a string.

        Args:
            cl: the class to get the name of
        """
        return self.cl.__name__

    def get_attrname(self, attr, hidden=True):
        """
        get the name of a hidden attribute as a string
        (i.e. "_cl__attr")

        Args:
            cl: the class the attribute belongs to
            attr: the attribute name itself
        """
        if not hidden:
            return f"{attr}"

        return f"_{self.classname}__{attr}"

    def attr_isnone(self, attr, hidden=True):
        """
        check if an attribute is none, returns logical
        value. True if not None and False if None

        Args:
            cl: the class for the attribute
            attr: the attribute
        """
        return getattr(self.cl, self.get_attrname(attr, hidden=hidden)) is None

    def attr_isnotnone(self, attr, hidden=True):
        """
        check if an attribute is none, returns logical
        value. True if not None and False if None

        Args:
            cl: the class for the attribute
            attr: the attribute
        """
        return (
            getattr(self.cl, self.get_attrname(attr, hidden=hidden)) is not None
        )

    def setattr_byname(self, attr, value, hidden=True):
        """
        set an attribute using its full name

        Args:
            cl: the class for the attribute
            attr: the attribute
            value: value to set the attribute to
        """
        setattr(self.cl, self.get_attrname(attr, hidden=hidden), value)

    def clear_class_attr(self, hidden=True):
        """
        clear all attributes associated with a
        particular class (set to None)

        Args:
            cl: the class to clear attributes from
        """
        #
        for key, value in vars(self.cl).items():
            if re.search("^<property object at .*>$", str(value)):
                if self.attr_isnotnone(key, hidden=hidden):
                    self.setattr_byname(key, None, hidden=hidden)
            # delattr(self, match)

    def _init_set_attr(self, hidden=True):
        """
        set all class attributes associated with a
        particular class (set to None) at init

        Args:
            cl: the class to clear attributes from
        """
        #
        if self.cl.mirrored_tables is None:
            return
        for key in self.cl.mirrored_tables:
            self.setattr_byname(key, None, hidden=hidden)
