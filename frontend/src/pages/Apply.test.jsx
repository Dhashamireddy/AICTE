import { renderToString } from "react-dom/server";
import { StaticRouter } from "react-router-dom/server";
import { describe, expect, it } from "vitest";
import Apply from "./Apply.jsx";

function render() {
  return renderToString(
    <StaticRouter location="/apply">
      <Apply />
    </StaticRouter>
  );
}

describe("Apply page", () => {
  it("asks for the programme group and offers every group", () => {
    const html = render();
    expect(html).toContain("Programme group");
    for (const label of [
      "Engineering and Technology", "Planning", "Applied Arts and Crafts", "Design",
      "Hotel Management and Catering Technology", "Computer Applications", "Management",
      "Other (not one of the groups above)",
    ]) {
      expect(html).toContain(label);
    }
  });

  it("still asks the institution questions", () => {
    const html = render();
    expect(html).toContain("Does any of this describe your institution?");
    expect(html).toContain("Central / State University");
    expect(html).toContain("Existing AICTE approval");
  });

  it("has the submit button and the proposed intake field", () => {
    const html = render();
    expect(html).toContain("Create application");
    expect(html).toContain("Proposed intake");
  });
});