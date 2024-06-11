{% if obj.display %}
   {% if is_own_page %}
:class:`~.{{ obj.id }}`
==========={{ "=" * obj.id | length }}

{% set classname = "." + obj.short_name %}

   {% endif %}
   {% set visible_children = obj.children|selectattr("display")|list %}
   {% set do_not_inherit_from = 'spatialdata.SpatialData' %}
   {% set do_not_inherit_from2 = 'Exception' %}

.. py:{{ obj.type }}:: {% if is_own_page %}{{ obj.id }}{% else %}{{ obj.id }}{% endif %}{% if obj.args %}({{ obj.args }}){% endif %}

   {% for (args, return_annotation) in obj.overloads %}
      {{ " " * (obj.type | length) }}   {{ obj.short_name }}{% if args %}({{ args }}){% endif %}

   {% endfor %}
   {% if obj.bases %}
      {% if "show-inheritance" in autoapi_options %}

   Bases: {% for base in obj.bases %} :class:`~.{{ base }}` {% if not loop.last %}, {% endif %}{% endfor %}
      {% endif %}
      
      {% set do_not_inherit = obj.bases | select("equalto", do_not_inherit_from)|list %}
      {% set do_not_inherit2 = obj.bases | select("equalto", do_not_inherit_from2)|list %}

      {% if do_not_inherit or do_not_inherit2 %}
         {% set own_page_children = visible_children|selectattr("inherited", "equalto", False)|list %}
      {% else %}
         {% set own_page_children = visible_children %}
      {% endif %}

      {% if "show-inheritance-diagram" in autoapi_options and obj.bases != ["object"] %}
   .. autoapi-inheritance-diagram:: {{ obj.obj["full_name"] }}
      :parts: 1
         {% if "private-members" in autoapi_options %}
      :private-bases:
         {% endif %}

      {% endif %}
   {% else %}
      {% set own_page_children = visible_children %}
   {% endif %}
   {% if obj.docstring %}

   {{ obj.docstring|indent(3) }}
   {% endif %}

   {% set own_page_children_public = own_page_children|selectattr("is_private_member", "equalto", False)|list %}
   {% set own_page_children_private = own_page_children|selectattr("is_private_member", "equalto", True)|list %}

   {% if is_own_page and own_page_children %}
      {% set visible_attributes = own_page_children_public|selectattr("type", "equalto", "attribute")|list %}
      {% if visible_attributes %}

   :class:`~.{{ obj.id }}` Attributes
   {{ "-" * obj.id|length }}------------------------

   .. autoapisummary::

               {% for attribute in visible_attributes %}
      {{ attribute.id }}
               {% endfor %}


        {% endif %}
        {% set visible_properties = own_page_children_public|selectattr("type", "equalto", "property")|list %}
        {% if visible_properties %}

   :class:`~.{{ obj.id }}` Properties
   {{ "-" * obj.id|length }}------------------------

   .. autoapisummary::

               {% for property in visible_properties %}
      {{ property.id }}
               {% endfor %}


        {% endif %}
        {% set visible_classes = own_page_children_public|selectattr("type", "equalto", "class")|list %}
        {% if visible_classes %}

   :class:`~.{{ obj.id }}` Classes
   {{ "-" * obj.id|length }}------------------------

   .. autoapisummary::

               {% for klass in visible_classes %}
      {{ klass.id }}
               {% endfor %}


        {% endif %}
        {% set visible_methods = own_page_children_public|selectattr("type", "equalto", "method")|list %}
        {% if visible_methods %}

   :class:`~.{{ obj.id }}` Methods
   {{ "-" * obj.id|length }}------------------------

   .. autoapisummary::

                  {% for method in visible_methods %}
      {{ method.id }}
                  {% endfor %}


        {% endif %}
        {% set visible_exceptions = own_page_children_public|selectattr("type", "equalto", "exception")|list %}
        {% if visible_exceptions %}

   :class:`~.{{ obj.id }}` Exceptions
   {{ "-" * obj.id|length }}------------------------

   .. autoapisummary::

               {% for exception in visible_exceptions %}
      {{ exception.id }}
               {% endfor %}


        {% endif %}
    {% endif %}

   {% set own_page_children_public_inherited = own_page_children_public|selectattr("inherited", "equalto", True)|list %}
   {% set own_page_children_public_base = own_page_children_public|selectattr("inherited", "equalto", False)|list %}
   {% set own_page_children_private = own_page_children_private|selectattr("inherited", "equalto", False)|list %}

   {% if is_own_page and own_page_children_public %}

   :class:`~.{{ obj.id }}` References
   {{ "-" * obj.id|length }}------------------------
   
   {% endif %}
   
   {% set visible_attributes = own_page_children_public_base|selectattr("type", "equalto", "attribute")|list %}
   {% if visible_attributes %}

   :class:`~.{{ obj.id }}` Attribute References
   {{ "^" * obj.id|length }}^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^

      {% for obj_item in visible_attributes %}

   {{ obj_item.render()|indent(3) }}
   
      {% endfor %}
   {% endif %}

   {% set visible_attributes = own_page_children_public_inherited|selectattr("type", "equalto", "attribute")|list %}
   {% if visible_attributes %}

   :class:`~.{{ obj.id }}` Inherited Attribute References
   {{ "^" * obj.id|length }}^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^

      {% for obj_item in visible_attributes %}

   {{ obj_item.render()|indent(3) }}
   
      {% endfor %}
   {% endif %}

   {% set visible_properties = own_page_children_public_base|selectattr("type", "equalto", "property")|list %}
   {% if visible_properties %}

   :class:`~.{{ obj.id }}` Property References
   {{ "^" * obj.id|length }}^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^

      {% for obj_item in visible_properties %}

   {{ obj_item.render()|indent(3) }}
   
      {% endfor %}
   {% endif %}

   {% set visible_properties = own_page_children_public_inherited|selectattr("type", "equalto", "property")|list %}
   {% if visible_properties %}

   :class:`~.{{ obj.id }}` Inherited Property References
   {{ "^" * obj.id|length }}^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^

      {% for obj_item in visible_properties %}

   {{ obj_item.render()|indent(3) }}
   
      {% endfor %}
   {% endif %}

   {% set visible_classes = own_page_children_public_base|selectattr("type", "equalto", "class")|list %}
   {% if visible_classes %}

   :class:`~.{{ obj.id }}` Class References
   {{ "^" * obj.id|length }}^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
      {% for obj_item in visible_classes %}

   {{ obj_item.render()|indent(3) }}
   
      {% endfor %}
   {% endif %}

   {% set visible_classes = own_page_children_public_inherited|selectattr("type", "equalto", "class")|list %}
   {% if visible_classes %}

   :class:`~.{{ obj.id }}` Inherited Class References
   {{ "^" * obj.id|length }}^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
      {% for obj_item in visible_classes %}

   {{ obj_item.render()|indent(3) }}
   
      {% endfor %}
   {% endif %}

   {% set visible_methods = own_page_children_public_base|selectattr("type", "equalto", "method")|list %}
   {% if visible_methods %}

   :class:`~.{{ obj.id }}` Method References
   {{ "^" * obj.id|length }}^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
      {% for obj_item in visible_methods %}

   {{ obj_item.render()|indent(3) }}
   
      {% endfor %}
   {% endif %}

   {% set visible_methods = own_page_children_public_inherited|selectattr("type", "equalto", "method")|list %}
   {% if visible_methods %}

   :class:`~.{{ obj.id }}` Inherited Method References
   {{ "^" * obj.id|length }}^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
      {% for obj_item in visible_methods %}

   {{ obj_item.render()|indent(3) }}
   
      {% endfor %}
   {% endif %}

   {% set visible_exceptions = own_page_children_public_base|selectattr("type", "equalto", "exception")|list %}
   {% if visible_exceptions %}

   :class:`~.{{ obj.id }}` Exception References
   {{ "^" * obj.id|length }}^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
      {% for obj_item in visible_exceptions %}

   {{ obj_item.render()|indent(3) }}
   
      {% endfor %}
   {% endif %}

   {% set visible_exceptions = own_page_children_public_inherited|selectattr("type", "equalto", "exception")|list %}
   {% if visible_exceptions %}

   :class:`~.{{ obj.id }}` Inherited Exception References
   {{ "^" * obj.id|length }}^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
      {% for obj_item in visible_exceptions %}

   {{ obj_item.render()|indent(3) }}
   
      {% endfor %}
   {% endif %}

   {% if is_own_page and own_page_children_private %}

   :class:`~.{{ obj.id }}` Private References
   {{ "-" * obj.id|length }}------------------------------
   
   {% endif %}

   {% set visible_attributes = own_page_children_private|selectattr("type", "equalto", "attribute")|list %}
   {% if visible_attributes %}

   :class:`~.{{ obj.id }}` Private Attribute References
   {{ "^" * obj.id|length }}^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^

      {% for obj_item in visible_attributes %}

   {{ obj_item.render()|indent(3) }}
   
      {% endfor %}
   {% endif %}

   {% set visible_properties = own_page_children_private|selectattr("type", "equalto", "property")|list %}
   {% if visible_properties %}

   :class:`~.{{ obj.id }}` Private Property References
   {{ "^" * obj.id|length }}^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^

      {% for obj_item in visible_properties %}

   {{ obj_item.render()|indent(3) }}
   
      {% endfor %}
   {% endif %}

   {% set visible_classes = own_page_children_private|selectattr("type", "equalto", "class")|list %}
   {% if visible_classes %}

   :class:`~.{{ obj.id }}` Private Class References
   {{ "^" * obj.id|length }}^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
      {% for obj_item in visible_classes %}

   {{ obj_item.render()|indent(3) }}
   
      {% endfor %}
   {% endif %}

   {% set visible_methods = own_page_children_private|selectattr("type", "equalto", "method")|list %}
   {% if visible_methods %}

   :class:`~.{{ obj.id }}` Private Method References
   {{ "^" * obj.id|length }}^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
      {% for obj_item in visible_methods %}

   {{ obj_item.render()|indent(3) }}
   
      {% endfor %}
   {% endif %}

   {% set visible_exceptions = own_page_children_private|selectattr("type", "equalto", "exception")|list %}
   {% if visible_exceptions %}

   :class:`~.{{ obj.id }}` Private Exception References
   {{ "^" * obj.id|length }}^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
      {% for obj_item in visible_exceptions %}

   {{ obj_item.render()|indent(3) }}
   
      {% endfor %}
   {% endif %}

{% endif %}