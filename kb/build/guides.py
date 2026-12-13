"""Source table for the PDF guides P2–P7 (AD-4): one entry per PDF, in doc_id order.

Titles, part numbers and releases are taken from each folder's SOURCE.md (and checked
against the PDF's first pages by the build). `family` picks the running header/footer
pattern; `head` is the book title printed in the Fusion running header.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Guide:
    doc_id: str
    source_id: str
    folder: str
    file: str
    title: str
    part_number: str
    release: str
    family: str  # fusion | ebs | p6
    head: str = ""  # Fusion running-header book title
    contents: tuple[int, int] | None = None  # P6: printed Contents pages
    toc: str | None = None  # P6: HTML table of contents (relative to the folder)


EBS = "oracle-ebs-122-hrms-guides"
EBS_RELEASE = "12.2"
FA = "FA Latest"

GUIDES: tuple[Guide, ...] = tuple(sorted((
    Guide("p2-fahdl", "P2", "oracle-hcm-data-loader", "hcm-data-loader.pdf",
          "HCM Data Loader", "G34704-05", FA, "fusion", head="HCM Data Loader"),
    Guide("p3-fahbo", "P3", "oracle-hcm-data-loading-business-objects",
          "hcm-data-loading-business-objects.pdf", "HCM Data Loading Business Objects",
          "G34705-18", FA, "fusion", head="HCM Data Loading Business Objects"),
    Guide("p4-faigh", "P4", "oracle-hcm-implementing-global-hr",
          "implementing-global-human-resources.pdf", "Implementing Global Human Resources",
          "G34712-13", FA, "fusion", head="Implementing Global Human Resources"),
    Guide("p5-e59055", "P5", EBS, "e59055.pdf",
          "Oracle HRMS Compensation and Benefits Management Guide", "E59055-13", EBS_RELEASE,
          "ebs"),
    Guide("p5-e59056", "P5", EBS, "e59056.pdf",
          "Oracle HRMS Configuring, Reporting, and System Administration Guide", "E59056-13",
          EBS_RELEASE, "ebs"),
    Guide("p5-e59057", "P5", EBS, "e59057.pdf",
          "Oracle HRMS Enterprise and Workforce Management Guide", "E59057-16", EBS_RELEASE,
          "ebs"),
    Guide("p5-e59058", "P5", EBS, "e59058.pdf", "Oracle HRMS FastFormula User Guide",
          "E59058-08", EBS_RELEASE, "ebs"),
    Guide("p5-e59059", "P5", EBS, "e59059.pdf", "Oracle HRMS Implementation Guide",
          "E59059-24", EBS_RELEASE, "ebs"),
    Guide("p5-e59060", "P5", EBS, "e59060.pdf",
          "Oracle HRMS Payroll Processing Management Guide", "E59060-18", EBS_RELEASE, "ebs"),
    Guide("p5-e59061", "P5", EBS, "e59061.pdf",
          "Oracle HRMS Window Navigation and Reports Guide", "E59061-11", EBS_RELEASE, "ebs"),
    Guide("p5-e59062", "P5", EBS, "e59062.pdf",
          "Oracle HRMS Workforce Sourcing, Deployment, and Talent Management Guide",
          "E59062-19", EBS_RELEASE, "ebs"),
    Guide("p6-e20378", "P6", "oracle-fusion-11-1-hcm-coexistence", "e20378.pdf",
          "Oracle Fusion Applications Coexistence for HCM Implementation Guide", "E20378-05",
          "11.1.7", "p6", contents=(3, 7), toc="e20378/toc.htm"),
    Guide("p7-fahex", "P7", "oracle-hcm-extracts", "hcm-extracts.pdf", "HCM Extracts",
          "G34706-06", FA, "fusion", head="HCM Extracts"),
), key=lambda g: g.doc_id))

# Guides whose bookmarks are too coarse to cite: every page is queued for story 1.4 to
# split by window heading (Kamal, 2026-12-13).
SECTION_SPLIT = {"p5-e59061": "4 bookmarks for 264 pages: split by window heading"}
