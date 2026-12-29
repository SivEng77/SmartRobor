package com.smartrobor.backend.planning.project.model;

/**
 * How an entrepreneur enters SmartRobor (chk_business_projects_entry_mode).
 * NEW projects start with idea/planning; EXISTING projects can start OPERATING immediately.
 */
public enum EntryMode {
    NEW,
    EXISTING
}
