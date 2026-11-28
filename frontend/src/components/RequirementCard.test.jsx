import { renderToString } from "react-dom/server";
import { describe, expect, it } from "vitest";
import RequirementCard from "./RequirementCard.jsx";

const base = {
  id: 1, category: "laboratories", title: "TEST ONLY lab", explanation: "Fake text.",
  applicability: { course_levels: ["diploma"] },
  section_ref: null, page_number: null, verified: false, verified_on: null,
};

describe("RequirementCard", () => {
  it("shows an unverified requirement with a warning and no reference", () => {
    const html = renderToString(<RequirementCard requirement={base} />);
    expect(html).toContain("Unverified");
    expect(html).not.toContain("Verified on");
    expect(html).toContain("No handbook reference yet");
  });

  it("shows a verified requirement with its section and page", () => {
    const html = renderToString(
      <RequirementCard requirement={{ ...base, verified: true, section_ref: "Section 1.1", page_number: 12, verified_on: "2026-01-15" }} />
    );
    expect(html).toContain("Verified");
    expect(html).not.toContain("Unverified");
    expect(html).toContain("Section 1.1, page 12");
    expect(html).toContain("2026-01-15");
  });

  it("describes who the requirement applies to", () => {
    const html = renderToString(<RequirementCard requirement={base} />);
    expect(html).toContain("Course level: Diploma");
  });
});