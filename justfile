set quiet := true

alias fmt := format

[doc("Format the code and sort imports in the whole project")]
[group("Dev")]
format *lib=".":
    uvx ruff format -- {{ lib }}
    uvx ruff check --fix --unsafe-fixes --select=I,W291,UP -- "{{ lib }}"

[doc("Check lint rules in the whole project. Pass --fix to fix the issues")]
[group("Dev")]
check *args=".":
    uvx ruff check {{ args }}
    uvx ty check {{ args }}
