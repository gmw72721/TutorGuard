import * as React from "react";
import { Modal } from "../ui/Modal";
import { Input } from "../ui/Input";
import { Button } from "../ui/Button";
import { Card } from "../ui/Card";
import { Search, AlertTriangle, FileText, CheckCircle2, ShieldAlert } from "lucide-react";
import { apiClient } from "../../lib/apiClient";
import { useMutation } from "@tanstack/react-query";
import type { FileSearchPreviewResponse } from "../../types/tutorguard";

interface FileSearchPreviewModalProps {
  questionId: string;
  open: boolean;
  onClose: () => void;
}

export function FileSearchPreviewModal({ questionId, open, onClose }: FileSearchPreviewModalProps) {
  const [query, setQuery] = React.useState("");
  
  const searchMutation = useMutation({
    mutationFn: (q: string) => apiClient.previewFileSearch(questionId, { query: q }),
  });

  const handleSearch = (e: React.FormEvent) => {
    e.preventDefault();
    if (!query.trim()) return;
    searchMutation.mutate(query.trim());
  };

  const data: FileSearchPreviewResponse | undefined = searchMutation.data;

  return (
    <Modal
      open={open}
      onClose={onClose}
      title="Preview Document Retrieval"
      description="Test how OpenAI File Search will retrieve context for this question."
      className="max-w-3xl"
    >
      <div className="p-6">
        <form onSubmit={handleSearch} className="flex gap-3 mb-6">
          <Input 
            className="flex-1"
            placeholder="Enter a test query (e.g. 'What is the formula for...')"
            value={query}
            onChange={(e) => setQuery(e.target.value)}
          />
          <Button type="submit" variant="primary" disabled={searchMutation.isPending || !query.trim()}>
            <Search className="h-4 w-4 mr-2" /> 
            {searchMutation.isPending ? "Searching..." : "Search"}
          </Button>
        </form>

        {searchMutation.isError && (
          <div className="rounded-xl border border-orange-200 bg-orange-50 p-4 mb-6 flex gap-3 text-orange-800 dark:border-orange-900/50 dark:bg-orange-900/10 dark:text-orange-300">
            <AlertTriangle className="h-5 w-5 shrink-0" />
            <div>
              <h4 className="font-semibold text-sm">Retrieval Preview Failed</h4>
              <p className="text-sm mt-1 opacity-90">Could not connect to the retrieval service or backend.</p>
            </div>
          </div>
        )}

        {data && (
          <div className="space-y-6">
            <div>
              <h4 className="text-sm font-bold text-slate-900 dark:text-slate-100 flex items-center gap-2 mb-3">
                <CheckCircle2 className="h-4 w-4 text-green-500" />
                Allowed Context ({data.results.length})
              </h4>
              
              {data.results.length === 0 ? (
                <div className="text-sm text-slate-500 dark:text-slate-400 bg-slate-50 dark:bg-slate-800/50 p-4 rounded-lg border border-slate-200 dark:border-slate-800">
                  No materials were returned for this query.
                </div>
              ) : (
                <div className="space-y-3">
                  {data.results.map((result, i) => (
                    <Card key={i} className="p-4 bg-slate-50 border-slate-200 dark:bg-slate-800/50 dark:border-slate-700">
                      <div className="flex items-center gap-2 mb-2">
                        <FileText className="h-4 w-4 text-blue-500" />
                        <span className="font-semibold text-sm text-slate-900 dark:text-slate-200">{result.filename}</span>
                        <span className="text-xs text-slate-500 dark:text-slate-400 bg-slate-200 dark:bg-slate-700 px-1.5 py-0.5 rounded">
                          Score: {result.score.toFixed(2)}
                        </span>
                      </div>
                      <p className="text-sm text-slate-700 dark:text-slate-300 italic pl-6 border-l-2 border-slate-300 dark:border-slate-600">
                        "{result.content}"
                      </p>
                    </Card>
                  ))}
                </div>
              )}
            </div>

            {data.blocked_materials.length > 0 && (
              <div>
                <h4 className="text-sm font-bold text-red-700 dark:text-red-400 flex items-center gap-2 mb-3">
                  <ShieldAlert className="h-4 w-4" />
                  Blocked by Policy ({data.blocked_materials.length})
                </h4>
                <div className="space-y-2">
                  {data.blocked_materials.map((blocked, i) => (
                    <div key={i} className="flex justify-between items-center p-3 rounded-lg border border-red-200 bg-red-50 dark:border-red-900/30 dark:bg-red-900/10">
                      <div className="flex items-center gap-2">
                        <FileText className="h-4 w-4 text-red-500" />
                        <span className="font-medium text-sm text-red-900 dark:text-red-300">{blocked.filename}</span>
                      </div>
                      <span className="text-xs font-semibold text-red-700 dark:text-red-400">
                        {blocked.reason}
                      </span>
                    </div>
                  ))}
                </div>
                <p className="text-xs text-slate-500 mt-2">
                  These materials matched the search query but were redacted before the LLM saw them because of the professor's exposure policy.
                </p>
              </div>
            )}
            
            <div className="text-xs text-slate-400 dark:text-slate-500 pt-4 border-t border-slate-100 dark:border-slate-800">
              Searched Vector Store: {data.vector_store_used || 'None'}
            </div>
          </div>
        )}
      </div>
    </Modal>
  );
}
