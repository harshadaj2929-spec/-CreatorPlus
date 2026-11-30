"""
backend/services/agents/__init__.py
------------------------------------
Agents sub-package for CreatorPulse AI v2.

The following agent modules are available inside this package:

* ``orchestrator`` – top-level agent that coordinates the pipeline.
* ``research``     – gathers market / audience research.
* ``strategy``     – builds content strategy from research output.
* ``writer``       – generates long-form written content.
* ``visual``       – produces visual / image prompts and briefs.
* ``critic``       – reviews and scores generated content.
* ``seo``          – search optimisation: keywords, tags, hashtags, alt text.
* ``repurpose``    – adapts content for different platforms / formats.
* ``publish``      – publishing prep: checklist, schedule, asset manifest.
"""

__all__ = [
    "orchestrator",
    "research",
    "strategy",
    "writer",
    "visual",
    "critic",
    "seo",
    "repurpose",
    "publish",
]
