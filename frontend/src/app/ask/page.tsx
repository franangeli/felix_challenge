import { AskPanel } from "@/components/AskPanel";

export default async function AskPage({ searchParams }: { searchParams: Promise<{ q?: string }> }) {
  const { q } = await searchParams;
  return (
    <div className="space-y-4">
      <h1 className="text-3xl font-bold tracking-tight">Ask the news</h1>
      <p className="text-muted">
        Company questions get a digest from SQL over the gold layer; anything more specific uses semantic search with
        ontology filters. Every point cites its sources.
      </p>
      <AskPanel
        initialQuestion={q ?? ""}
        autoRun={Boolean(q)}
        examples={[
          "What has the news said about AMZN?",
          "What did the news say about Nvidia export controls?",
          "Which companies announced acquisitions?",
          "Compare Walmart and Amazon delivery news",
          "GOOGL regulation news last 30 days",
        ]}
      />
    </div>
  );
}
