{{ fullname | escape | underline}}

.. automodule:: {{ fullname }}

{% if classes %}
   {% for objname in classes %}

.. autoclass:: {{fullname}}::{{ objname }}
   :members:

{%- endfor %}
{% endif %}