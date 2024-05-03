{% if obj.display %}
   {% if is_own_page %}
:py:mod:`{{ obj.id }}`
=========={{ "=" * obj.id|length }}

.. py:module:: {{ obj.name }}

      {% if obj.docstring %}
.. autoapi-nested-parse::

   {{ obj.docstring|indent(3) }}

      {% endif %}

      {% set visible_children = obj.children %}

      {% if visible_children %}

         {% set visible_classes = visible_children|selectattr("type", "equalto", "class")|list %}   
         {% set mod_classes = [] %}
         {%- for child in visible_classes -%}
            {% if obj.qual_name in child.obj["original_path"] %}
               {% set _ = mod_classes.append(child) %}
            {% endif %}
            {% if not child.obj["original_path"] %}
               {% set _ = mod_classes.append(child) %}
            {% endif %}
         {%- endfor %}
            
         {% if mod_classes %}

`{{ obj.short_name }}` Classes
{{ "-" * obj.id|length }}------------

.. toctree::
   :hidden:

            {% for klass in mod_classes %}
               {% if klass.obj["original_path"] | replace(".", "/") %}
   /_generated/{{ klass.obj["original_path"]  | replace(".", "/") }}
               {% else %}
   /_generated/{{ klass.obj["full_name"]  | replace(".", "/") }}
               {% endif %}
            {% endfor %}

.. autoapisummary::

            {% for klass in mod_classes %}
               {% if klass.obj["original_path"] %}
   {{ klass.obj["original_path"]  }}
               {% else %}
   {{ klass.obj["full_name"]  }}
               {% endif %}
            {% endfor %}
         {% endif %}

         {% set visible_functions = visible_children|selectattr("type", "equalto", "function")|list %}   
         {% set mod_functions = [] %}
         {%- for child in visible_functions -%}
            {% if obj.qual_name in child.obj["original_path"] %}
               {% set _ = mod_functions.append(child) %}
            {% endif %}
            {% if not child.obj["original_path"] %}
               {% set _ = mod_functions.append(child) %}
            {% endif %}
         {%- endfor %}
            
         {% if mod_functions %}

`{{ obj.short_name }}` Functions
{{ "-" * obj.id|length }}------------

.. toctree::
   :hidden:

            {% for function in mod_functions %}
               {% if function.obj["original_path"] | replace(".", "/") %}
   /_generated/{{ function.obj["original_path"]  | replace(".", "/") }}
               {% else %}
   /_generated/{{ function.obj["full_name"]  | replace(".", "/") }}
               {% endif %}
            {% endfor %}

.. autoapisummary::

            {% for function in mod_functions %}
               {% if function.obj["original_path"] %}
   {{ function.obj["original_path"]  }}
               {% else %}
   {{ function.obj["full_name"]  }}
               {% endif %}
            {% endfor %}
         {% endif %}

         {% set visible_exceptions = visible_children|selectattr("type", "equalto", "exception")|list %}   
         {% set mod_exceptions = [] %}
         {%- for child in visible_exceptions -%}
            {% if obj.qual_name in child.obj["original_path"] %}
               {% set _ = mod_exceptions.append(child) %}
            {% endif %}
            {% if not child.obj["original_path"] %}
               {% set _ = mod_exceptions.append(child) %}
            {% endif %}
         {%- endfor %}
            
         {% if mod_exceptions %}

`{{ obj.short_name }}` Exceptions
{{ "-" * obj.id|length }}------------------

.. toctree::
   :hidden:

            {% for exception in mod_exceptions %}
               {% if exception.obj["original_path"] | replace(".", "/") %}
   /_generated/{{ exception.obj["original_path"]  | replace(".", "/") }}
               {% else %}
   /_generated/{{ exception.obj["full_name"]  | replace(".", "/") }}
               {% endif %}
            {% endfor %}

.. autoapisummary::

            {% for exception in mod_exceptions %}
               {% if exception.obj["original_path"] %}
   {{ exception.obj["original_path"]  }}
               {% else %}
   {{ exception.obj["full_name"]  }}
               {% endif %}
            {% endfor %}
         {% endif %}
      {% endif %}
   {% endif %}

   {% block subpackages %}
   {% set visible_subpackages = obj.subpackages|selectattr("display")|list %}
   {% set visible_submodules = obj.submodules|selectattr("display")|list %}
   {% if visible_subpackages or visible_submodules %}

`{{ obj.short_name }}` Module References
{{ "-" * obj.id|length }}-----------------------

.. toctree::
   :hidden:

      {% for subpackage in visible_subpackages %}
   {{ subpackage.include_path }}
      {% endfor %}
      {% for submodule in visible_submodules %}
   {{ submodule.include_path }}
      {% endfor %}

.. autoapisummary::
   
      {% for subpackage in visible_subpackages %}
   {{ subpackage.id }}
      {% endfor %}
      {% for submodule in visible_submodules %}
   {{ submodule.id }}
      {% endfor %}

   {% endif %}
   {% endblock %}

{% endif %}
