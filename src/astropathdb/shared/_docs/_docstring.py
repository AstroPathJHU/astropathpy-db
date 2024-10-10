"""
Create docstrings for inherited classes kwargs

Logic is from matplotlib\\:
https://github.com/matplotlib/matplotlib/blob/main/lib/matplotlib/_docstring.py
"""

# pylint: disable=import-outside-toplevel
# pylint: disable=super-init-not-called

import inspect

# from matplotlib._api import recursive_subclasses


def recursive_subclasses(cls):
    """Yield *cls* and direct and indirect subclasses of *cls*.
    Added directly to remove version dep.
    """
    yield cls
    for subcls in cls.__subclasses__():
        yield from recursive_subclasses(subcls)


class Substitution:
    """
    From matplotlib, but also include type annotations
    """

    def __init__(self, *args, **kwargs):
        if args and kwargs:
            raise TypeError("Only positional or keyword args are allowed")
        self.params = args or kwargs
        self.types = {}

    def __call__(self, func):
        #
        if not func.__doc__:
            return func
        #
        func.__doc__ = inspect.cleandoc(func.__doc__) % self.params
        #
        classes = [
            class_
            for class_ in list(self.params.keys())
            if class_.endswith(":args")
        ]
        #
        if not classes:
            return func
        #
        annotations = {}
        #
        if hasattr(func, "__annotations__"):
            annotations = func.__annotations__
        if (
            len(annotations) == 0
            and hasattr(func, "__init__")
            and hasattr(func.__init__, "__annotations__")
        ):
            annotations = func.__init__.__annotations__
        #
        for key in classes:
            annotations.update(self.types[key])
        #
        func.__annotations__ = annotations
        #
        return func

    def update(self, *args, **kwargs):
        """
        Update ``self.params`` (which must be a dict) with the supplied args.
        """
        self.params.update(*args, **kwargs)


class _PathsKwdocLoader(dict):
    def __missing__(self, key):
        if not key.endswith(":args"):
            raise KeyError(key)
        name = key[: -len(":args")]
        name = name.strip()

        from astropathdb.astrodb.dbconnect import SciBase

        try:
            elem = False
            cls = None
            for cls in recursive_subclasses(SciBase):
                if cls.__name__ == name:
                    elem = True
                    break
            if not elem:
                from astropathdb.plotting.vizbase import VizBase

                for cls in recursive_subclasses(VizBase):
                    if cls.__name__ == name:
                        elem = True
                        break
        except ValueError as e:
            raise KeyError(key) from e
        if not elem:
            raise KeyError(key)
        return self.setdefault(key, self.extract_kwdoc_for_kwargs(cls))

    def extract_kwdoc_for_kwargs(self, cls):
        """Extract only the kwargs-related section from the docstring."""
        doc = cls.__doc__
        if doc is None:
            return ""

        # Clean and split the docstring into lines
        lines = inspect.cleandoc(doc).splitlines()
        # Find the "Args:" section and only keep the part related to kwargs
        is_args_section = False
        in_kwargs_section = False
        filtered_lines = []

        for line in lines:
            #
            if "Args:" in line:
                is_args_section = True
                continue
            #
            if not is_args_section:
                continue
            #
            if line == "":  # empty line indicates end of args
                break
            #
            if line.strip().startswith("**kwargs:"):
                in_kwargs_section = True
                continue
            #
            indent = len(line) - len(line.lstrip())
            #
            if in_kwargs_section:
                if indent == 4:  # indent 4 indicates a new parameter
                    in_kwargs_section = False
                else:
                    continue
            #
            filtered_lines.append(line)

        return ("\n".join(filtered_lines)).lstrip()


class _PathsKwdocTypesLoader(dict):
    def __missing__(self, key):
        if not key.endswith(":args"):
            raise KeyError(key)
        name = key[: -len(":args")]
        name = name.strip()

        from astropathdb.astrodb.dbconnect import SciBase

        try:
            elem = False
            cls = None
            for cls in recursive_subclasses(SciBase):
                if cls.__name__ == name:
                    elem = True
                    break
            if not elem:
                from astropathdb.plotting.vizbase import VizBase

                for cls in recursive_subclasses(VizBase):
                    if cls.__name__ == name:
                        elem = True
                        break
        except ValueError as e:
            raise KeyError(key) from e
        if not elem:
            raise KeyError(key)
        annotations = {}
        if hasattr(cls, "__annotations__"):
            annotations = cls.__annotations__
        if (
            len(annotations) == 0
            and hasattr(cls, "__init__")
            and hasattr(cls.__init__, "__annotations__")
        ):
            annotations = cls.__init__.__annotations__
        return self.setdefault(key, annotations)


class _PathsKwdocSubstitution(Substitution):
    """
    A `.Substitution` with two additional features
    """

    def __init__(self):
        self.params = _PathsKwdocLoader()
        # self.params["path_io_note"] = SUB_PATH_IO_NOTE
        self.types = _PathsKwdocTypesLoader()

    def __call__(self, obj):
        super().__call__(obj)
        # if isinstance(obj, type) and obj.__init__ != object.__init__:
        #    self(obj.__init__)
        return obj


interpd = _PathsKwdocSubstitution()
