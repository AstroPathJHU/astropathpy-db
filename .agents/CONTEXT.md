# Agents CONTENTS

Folder contains skills for AI agents that may be used to develop this project.

## Plans & Memories

In progress plans should be saved in the `.agents/plans` directory and context for the plans should be save in `.agents/memories`. When anything in the memories state changes the main agent should update memories and/or plans before completing the task (agents md points them here).

The files in `.agents/reflections` are created after a task completes. A task is prompted to perform reflection on any user skills used, tension felt, or correction from the user and suggest improvements to the skills. Then it writes out any suggested improvements to the reflections folder. The skill `self-improvement-reflection`. 