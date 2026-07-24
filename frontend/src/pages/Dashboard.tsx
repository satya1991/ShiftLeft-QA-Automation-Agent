import StartWorkflow from "../components/StartWorkflow";
import PendingReviews from "../components/PendingReviews";
import WorkflowHistory from "../components/WorkflowHistory";

export default function Dashboard() {
  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-gray-900">QA Dashboard</h1>
        <p className="mt-1 text-sm text-gray-500">
          Start a contract-driven QA workflow from a Jira story. AI generates
          locator contracts, BDD test plans, and developer guidelines — then
          pauses for your review before writing Playwright code.
        </p>
      </div>

      <StartWorkflow />
      <PendingReviews />
      <WorkflowHistory />
    </div>
  );
}
