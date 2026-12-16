import type { ValidationReport } from "../api/types";
import { validationLines } from "../validation/lines";

export function ValidationPanel({ report }: { report: ValidationReport }) {
  const { rejections, flags } = validationLines(report);
  return (
    <section className="panel validation" aria-label="Validation">
      <p className={report.valid ? "valid" : "rejected"}>
        {report.valid ? "Plan valid" : "Plan rejected"} · {rejections.length} rejection{rejections.length === 1 ? "" : "s"} · {flags.length} flag
        {flags.length === 1 ? "" : "s"}
      </p>
      {rejections.length > 0 && (
        <ul className="rejections" aria-label="Rejections">
          {rejections.map((line, index) => (
            <li key={index}>{line}</li>
          ))}
        </ul>
      )}
      {flags.length > 0 && (
        <ul className="flags" aria-label="Flags">
          {flags.map((line, index) => (
            <li key={index}>{line}</li>
          ))}
        </ul>
      )}
    </section>
  );
}
