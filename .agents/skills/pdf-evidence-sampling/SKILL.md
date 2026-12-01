---
name: pdf-evidence-sampling
description: Selects small, question-specific observations from an authorized PDF and escalates from object inspection to page crops or a reader journey when the evidence requires it.
---

# PDF evidence sampling

## Contract

- **What:** Answer one document question with the smallest observation that can establish it.
- **When:** A team needs to investigate an export, compare versions, or decide which pages merit close inspection.
- **Result:** A local summary naming the observed pages, representation, result, and the next observation when the question remains open.
- **Boundaries:** The owner authorizes the document and any network observations separately. Limit parsing to trusted files in the exercise. For unfamiliar files, use an isolated parser with resource, runtime and network limits.

## Choose evidence that answers the question

| Reader question | First observation | Escalate when |
| --- | --- | --- |
| Is the expected author present? | Compare the exact expected author with PDF Info locally. | XMP, visible credit, or a signature carries another identity. Inspect its own field. |
| Did the export retain clickable actions? | Count annotated links by action kind on the named pages. | A missing action, swapped target or misplaced rectangle matters. Compare with independently expected labels and geometry. |
| Why did the file grow? | Inspect encoded image lengths, filters, dimensions and repeated object identities. | Compare largest placements, decoded pixels, masks and color handling before choosing a replacement. |
| Can a reader distinguish the smallest labels? | Render a crop of the densest placement at its intended scale. | Reading order or font substitution is uncertain. Inspect the whole page or use a second viewer. |
| Can a reader use the destination? | Compare the local action with the owner's expected route. | An approved public destination needs a bounded request, fragment check or actual UI-state observation. |

## Rules

### Rule: Start with a specific claim

Name the artifact, independent expectation and observation unit. A link count can locate navigation-heavy pages. It cannot detect two swapped targets. Compare page, label, rectangle and target when action identity matters. A file digest establishes byte identity across copies and leaves visual and semantic interpretation to other checks.

### Rule: Detail is an explicit second step

Start with counts and booleans. Keep exact metadata, full extracted text, targets, internal object dumps and images local until the receiving question needs one of them. Structural inspection avoids rendering pages that cannot change the decision. Estimate savings from actual request sizes if a numeric token claim matters. A smaller returned representation alone establishes a smaller input payload.

### Rule: Preserve the sampling boundary

Name selected page numbers and why each page can change the decision. Choose a counterexample as well as a successful case. An omitted page remains unexamined. Text extraction, image-object inspection, rendered pixels and a viewer journey answer different questions. For a scan, try one cropped OCR region and compare with the visible marks before expanding. Record the renderer, scale and crop for a repeatable comparison.

## Exercise and recovery

Run the [local sampling exercise](README.md) with the author the owner expects. A mismatched author returns a failing exit status and a Boolean. A passing result covers PDF Info and the reported link inventory on the selected pages. Keep ambiguous results explicit, then inspect the smallest additional object, crop or reader action. The [tool and compression guide](references/tool-selection.md) connects common findings with appropriate next observations.
