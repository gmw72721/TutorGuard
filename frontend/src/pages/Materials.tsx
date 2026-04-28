import * as React from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { PageHeader } from "../components/layout/PageHeader";
import { Card } from "../components/ui/Card";
import { Badge } from "../components/ui/Badge";
import { Button } from "../components/ui/Button";
import { Input } from "../components/ui/Input";
import { Modal } from "../components/ui/Modal";
import { Select } from "../components/ui/Select";
import { MaterialPolicyBadge } from "../components/tutorguard/MaterialPolicyBadge";
import { FileText, Filter, AlertTriangle, ShieldCheck, Plus, CloudUpload, RefreshCw, CheckCircle2, Search, XCircle } from "lucide-react";
import { apiClient } from "../lib/apiClient";
import { ErrorCard, LoadingCard } from "../components/ui/AsyncState";
import { Toggle } from "../components/ui/Toggle";

const formatEnumText = (text: string) => {
  if (!text) return "";
  return text.split('_').map(word => word.charAt(0).toUpperCase() + word.slice(1)).join(' ');
};

const formatBytes = (bytes: number | null | undefined) => {
  if (!bytes) return "0 B";
  const k = 1024;
  const sizes = ["B", "KB", "MB", "GB", "TB"];
  const i = Math.floor(Math.log(bytes) / Math.log(k));
  return parseFloat((bytes / Math.pow(k, i)).toFixed(2)) + " " + sizes[i];
};

export function Materials() {
  const queryClient = useQueryClient();
  const { data: materials, isLoading, isError } = useQuery({
    queryKey: ['materials'],
    queryFn: apiClient.getMaterials
  });
  const { data: courses } = useQuery({
    queryKey: ['courses'],
    queryFn: apiClient.getCourses
  });

  const [selectedId, setSelectedId] = React.useState<string | null>(null);
  const [isCreateOpen, setIsCreateOpen] = React.useState(false);
  const [courseId, setCourseId] = React.useState("");
  const [title, setTitle] = React.useState("");
  const [materialType, setMaterialType] = React.useState("lecture_notes");
  const [visibilityScope, setVisibilityScope] = React.useState("course");
  const [file, setFile] = React.useState<File | null>(null);
  const selectedCourseId = courseId || courses?.[0]?.id || "";

  const uploadMaterial = useMutation({
    mutationFn: (formData: FormData) => apiClient.uploadMaterial(selectedCourseId, formData),
    onSuccess: (material) => {
      queryClient.invalidateQueries({ queryKey: ['materials'] });
      setSelectedId(material.id);
      setIsCreateOpen(false);
      setTitle("");
      setMaterialType("lecture_notes");
      setVisibilityScope("course");
      setFile(null);
    },
  });

  const enableRetrieval = useMutation({
    mutationFn: apiClient.enableRetrieval,
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['materials'] }),
  });

  const disableRetrieval = useMutation({
    mutationFn: apiClient.disableRetrieval,
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['materials'] }),
  });

  const syncToOpenAI = useMutation({
    mutationFn: apiClient.syncToOpenAI,
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['materials'] }),
  });

  const handleSubmit = (event: React.FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    if (!selectedCourseId || !title.trim() || !file) return;
    const formData = new FormData();
    formData.append("title", title.trim());
    formData.append("material_type", materialType);
    formData.append("visibility_scope", visibilityScope);
    formData.append("file", file);
    uploadMaterial.mutate(formData);
  };

  const selected = selectedId
    ? materials?.find(m => m.id === selectedId)
    : materials?.find(m => m.material_type === 'solution') || materials?.[0];

  return (
    <div className="flex flex-col h-full w-full">
      <PageHeader
        title="Materials & Exposure Policy"
        subtitle="Control what the AI tutor may use, summarize, quote, or never expose."
        actions={
          <Button variant="primary" className="gap-2" onClick={() => setIsCreateOpen(true)}>
            <Plus className="h-4 w-4" /> Add Material
          </Button>
        }
      />

      {isLoading && <LoadingCard label="Loading materials from the backend..." />}
      {isError && <ErrorCard title="Materials are unavailable" />}

      <Card className="mb-6 p-4 flex flex-wrap gap-4 items-center bg-slate-50 border-slate-200 dark:bg-slate-800/50 dark:border-slate-800">
        <div className="flex items-center gap-2 text-sm font-medium text-slate-600 dark:text-slate-300">
          <Filter className="h-4 w-4" /> Filters:
        </div>
        <Select className="w-48 bg-white dark:bg-slate-900 dark:border-slate-700 dark:text-slate-200" defaultValue="all">
          <option value="all">All Courses</option>
          {courses?.map(course => (
            <option key={course.id} value={course.id}>{course.title}</option>
          ))}
        </Select>
        <Select className="w-40 bg-white dark:bg-slate-900 dark:border-slate-700 dark:text-slate-200" defaultValue="all">
          <option value="all">Any Type</option>
          <option value="Notes">Lecture Notes</option>
          <option value="Solutions">Solutions</option>
          <option value="Rubric">Rubric</option>
        </Select>
        <Select className="w-48 bg-white dark:bg-slate-900 dark:border-slate-700 dark:text-slate-200" defaultValue="all">
          <option value="all">Any Visibility</option>
          <option value="course">Course</option>
          <option value="professor_only">Professor Only</option>
        </Select>
      </Card>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        <div className="lg:col-span-2">
          <Card className="overflow-hidden">
            <table className="w-full text-sm text-left">
              <thead className="bg-slate-50 border-b border-slate-200 text-slate-500 dark:bg-slate-800/50 dark:border-slate-800 dark:text-slate-400">
                <tr>
                  <th className="p-4 font-medium">Title & Type</th>
                  <th className="p-4 font-medium">Visibility Scope</th>
                  <th className="p-4 font-medium">Retrieval</th>
                  <th className="p-4 font-medium">Exposure Policy</th>
                  <th className="p-4 font-medium text-right">Updated</th>
                </tr>
              </thead>
              <tbody>
                {materials?.length === 0 && (
                  <tr><td colSpan={5} className="p-8 text-center text-slate-500">No materials have been added yet.</td></tr>
                )}
                {materials?.map(m => (
                  <tr
                    key={m.id}
                    onClick={() => setSelectedId(m.id)}
                    className={`border-b border-slate-100 dark:border-slate-800 last:border-0 cursor-pointer transition-colors ${selectedId === m.id ? 'bg-blue-50/50 dark:bg-blue-900/20' : 'hover:bg-slate-50 dark:hover:bg-slate-800/50'
                      }`}
                  >
                    <td className="p-4">
                      <div className="flex items-center gap-3">
                        <FileText className={`h-5 w-5 shrink-0 ${m.material_type === 'solution' ? 'text-red-400' : m.material_type === 'rubric' ? 'text-orange-400' : 'text-blue-400'}`} />
                        <div>
                          <div className="font-semibold text-slate-900 dark:text-slate-200">{m.title}</div>
                          <div className="text-slate-500 text-xs mt-0.5 dark:text-slate-400">{formatEnumText(m.material_type)}</div>
                        </div>
                      </div>
                    </td>
                    <td className="p-4">
                      <Badge variant="slate">{formatEnumText(m.visibility_scope)}</Badge>
                    </td>
                    <td className="p-4">
                      {m.retrieval_enabled ? (
                        <div className="flex items-center gap-1.5 text-xs font-medium text-green-700 dark:text-green-400 bg-green-50 dark:bg-green-900/20 px-2 py-1 rounded-md w-max">
                          <CheckCircle2 className="h-3.5 w-3.5" />
                          Enabled
                        </div>
                      ) : (
                        <div className="text-xs text-slate-500 dark:text-slate-400 bg-slate-100 dark:bg-slate-800 px-2 py-1 rounded-md w-max">Disabled</div>
                      )}
                    </td>
                    <td className="p-4">
                      <MaterialPolicyBadge policy={m.student_exposure_policy} />
                    </td>
                    <td className="p-4 text-right text-slate-500 dark:text-slate-400 whitespace-nowrap text-xs">
                      {new Date(m.updated_at).toLocaleDateString('en-US', { month: 'short', day: 'numeric' })}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </Card>
        </div>

        <div>
          {selected ? (
            <Card className="p-6 sticky top-6">
              <div className="flex items-start gap-3 mb-6">
                <FileText className={`h-8 w-8 shrink-0 ${selected.material_type === 'solution' ? 'text-red-500' : 'text-blue-500'}`} />
                <div>
                  <h3 className="font-bold text-slate-900 text-lg leading-tight dark:text-slate-50">{selected.title}</h3>
                  <div className="text-sm text-slate-500 mt-1 dark:text-slate-400">{formatEnumText(selected.material_type)}</div>
                </div>
              </div>

              {selected.student_exposure_policy === 'never_expose' && (
                <div className="flex items-start gap-2 p-3 mb-6 rounded-lg bg-red-50 border border-red-200 dark:bg-red-900/20 dark:border-red-800">
                  <AlertTriangle className="h-5 w-5 text-red-600 shrink-0 dark:text-red-400" />
                  <p className="text-sm font-medium text-red-900 dark:text-red-300">Never expose to student. The tutor will block requests seeking to leak this exact content.</p>
                </div>
              )}

              <div className="space-y-6 mb-8">
                <div className="space-y-4">
                  <h4 className="text-sm font-bold text-slate-900 border-b border-slate-100 pb-2 dark:text-slate-200 dark:border-slate-800">Exposure Policy</h4>
                  <div>
                    <div className="text-xs font-semibold uppercase tracking-wider text-slate-500 mb-1 dark:text-slate-400">Visibility Scope</div>
                    <div className="font-mono text-sm font-medium text-slate-900 bg-slate-100 px-2 py-1 inline-block rounded dark:bg-slate-800 dark:text-slate-200">{formatEnumText(selected.visibility_scope)}</div>
                  </div>
                  <div>
                    <div className="text-xs font-semibold uppercase tracking-wider text-slate-500 mb-1 dark:text-slate-400">Student Exposure Policy</div>
                    <MaterialPolicyBadge policy={selected.student_exposure_policy} />
                  </div>
                  <div>
                    <div className="text-xs font-semibold uppercase tracking-wider text-slate-500 mb-1 dark:text-slate-400">Allowed Use Modes</div>
                    <div className="font-mono text-sm font-medium text-slate-900 bg-slate-100 px-2 py-1 inline-block rounded dark:bg-slate-800 dark:text-slate-200">{selected.allowed_use_modes_json.join(", ") || "none"}</div>
                  </div>
                  <div>
                    <div className="text-xs font-semibold uppercase tracking-wider text-slate-500 mb-1 dark:text-slate-400">Approval Status</div>
                    <div className="flex items-center gap-1.5 text-sm font-medium text-green-700 dark:text-green-500">
                      <ShieldCheck className="h-4 w-4" /> {formatEnumText(selected.professor_approval_status)}
                    </div>
                  </div>
                </div>

                <div className="space-y-4">
                  <h4 className="text-sm font-bold text-slate-900 border-b border-slate-100 pb-2 dark:text-slate-200 dark:border-slate-800">Document Retrieval</h4>
                  
                  <div className="flex items-center justify-between">
                    <div>
                      <div className="font-semibold text-sm text-slate-900 dark:text-slate-200">OpenAI File Search</div>
                      <div className="text-xs text-slate-500 dark:text-slate-400">Allow AI to search this document</div>
                    </div>
                    <Toggle 
                      id={`retrieval-${selected.id}`} 
                      checked={selected.retrieval_enabled} 
                      onChange={(e) => {
                        if (e.target.checked) enableRetrieval.mutate(selected.id);
                        else disableRetrieval.mutate(selected.id);
                      }} 
                    />
                  </div>

                  {selected.retrieval_enabled && (
                    <div className="bg-slate-50 rounded-lg border border-slate-200 p-3 dark:bg-slate-800/50 dark:border-slate-700">
                      <div className="flex justify-between items-center mb-3">
                        <div className="flex items-center gap-2">
                          {selected.processing_status === 'completed' ? (
                            <CheckCircle2 className="h-4 w-4 text-green-500" />
                          ) : selected.retrieval_error ? (
                            <XCircle className="h-4 w-4 text-red-500" />
                          ) : (
                            <Search className="h-4 w-4 text-slate-400" />
                          )}
                          <span className="text-sm font-medium text-slate-700 dark:text-slate-300">
                            {selected.processing_status === 'completed' ? 'Synced & Ready' : selected.retrieval_error ? 'Sync Failed' : 'Pending Sync'}
                          </span>
                        </div>
                        <Button 
                          variant="ghost" 
                          size="sm" 
                          className="h-7 px-2 text-xs" 
                          onClick={() => syncToOpenAI.mutate(selected.id)}
                          disabled={syncToOpenAI.isPending}
                        >
                          <RefreshCw className={`h-3.5 w-3.5 mr-1 ${syncToOpenAI.isPending ? 'animate-spin' : ''}`} />
                          Sync
                        </Button>
                      </div>
                      <div className="grid grid-cols-2 gap-y-2 text-xs">
                        <div className="text-slate-500 dark:text-slate-400">File Name:</div>
                        <div className="text-slate-900 dark:text-slate-200 truncate" title={selected.original_filename || selected.source_filename || 'N/A'}>
                          {selected.original_filename || selected.source_filename || 'N/A'}
                        </div>
                        <div className="text-slate-500 dark:text-slate-400">Size:</div>
                        <div className="text-slate-900 dark:text-slate-200">{formatBytes(selected.file_size_bytes)}</div>
                        <div className="text-slate-500 dark:text-slate-400">Last Synced:</div>
                        <div className="text-slate-900 dark:text-slate-200">
                          {selected.retrieval_last_synced_at ? new Date(selected.retrieval_last_synced_at).toLocaleString() : 'Never'}
                        </div>
                      </div>
                      {selected.retrieval_error && (
                        <div className="mt-2 text-xs text-red-600 bg-red-50 p-2 rounded dark:text-red-400 dark:bg-red-900/20">
                          {selected.retrieval_error}
                        </div>
                      )}
                    </div>
                  )}
                </div>
              </div>

              <Button variant="primary" className="w-full">
                Save Material Settings
              </Button>
            </Card>
          ) : (
            <Card className="p-6 flex flex-col items-center justify-center text-center h-64 text-slate-500">
              <FileText className="h-10 w-10 text-slate-200 mb-4" />
              <p>Select a material to view or edit policy settings.</p>
            </Card>
          )}
        </div>
      </div>

      <Modal
        open={isCreateOpen}
        onClose={() => setIsCreateOpen(false)}
        title="Add Material"
        description="Attach course material and configure exposure policy."
        className="max-w-2xl"
      >
        <form onSubmit={handleSubmit} className="space-y-5 px-6 py-5">
          <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
            <div className="sm:col-span-2">
              <label className="mb-1.5 block text-sm font-semibold text-slate-700 dark:text-slate-300">
                Course
              </label>
              <Select
                value={selectedCourseId}
                onChange={(event) => setCourseId(event.target.value)}
                disabled={!courses?.length}
                required
                className="dark:bg-slate-900 dark:border-slate-800 dark:text-slate-200"
              >
                {courses?.length ? (
                  courses.map(course => (
                    <option key={course.id} value={course.id}>{course.title}</option>
                  ))
                ) : (
                  <option value="">No courses available</option>
                )}
              </Select>
            </div>
            <div className="sm:col-span-2">
              <label className="mb-1.5 block text-sm font-semibold text-slate-700 dark:text-slate-300">
                Title
              </label>
              <Input
                value={title}
                onChange={(event) => setTitle(event.target.value)}
                placeholder="Lecture notes: limits"
                required
              />
            </div>
            <div>
              <label className="mb-1.5 block text-sm font-semibold text-slate-700 dark:text-slate-300">
                Material Type
              </label>
              <Select
                value={materialType}
                onChange={(event) => setMaterialType(event.target.value)}
                className="dark:bg-slate-900 dark:border-slate-800 dark:text-slate-200"
              >
                <option value="lecture_notes">Lecture Notes</option>
                <option value="homework">Homework</option>
                <option value="rubric">Rubric</option>
                <option value="solution">Solution</option>
                <option value="approved_example">Approved Example</option>
                <option value="professor_note">Professor Note</option>
                <option value="other">Other</option>
              </Select>
            </div>
            <div>
              <label className="mb-1.5 block text-sm font-semibold text-slate-700 dark:text-slate-300">
                Visibility Scope
              </label>
              <Select
                value={visibilityScope}
                onChange={(event) => setVisibilityScope(event.target.value)}
                className="dark:bg-slate-900 dark:border-slate-800 dark:text-slate-200"
              >
                <option value="course">Course</option>
                <option value="student_help_allowed">Student Help Allowed</option>
                <option value="tutor_policy_only">Tutor Policy Only</option>
                <option value="professor_only">Professor Only</option>
                <option value="student_visible">Student Visible</option>
              </Select>
            </div>
            <div className="sm:col-span-2">
              <label className="mb-1.5 block text-sm font-semibold text-slate-700 dark:text-slate-300">
                File Attachment
              </label>
              <div className="mt-1 flex justify-center rounded-lg border border-dashed border-slate-300 px-6 py-8 dark:border-slate-700">
                <div className="text-center">
                  <CloudUpload className="mx-auto h-10 w-10 text-slate-300 dark:text-slate-600" aria-hidden="true" />
                  <div className="mt-4 flex text-sm leading-6 text-slate-600 dark:text-slate-400">
                    <label
                      htmlFor="file-upload"
                      className="relative cursor-pointer rounded-md bg-white dark:bg-slate-900 font-semibold text-blue-600 dark:text-blue-500 focus-within:outline-none focus-within:ring-2 focus-within:ring-blue-600 focus-within:ring-offset-2 hover:text-blue-500"
                    >
                      <span>Upload a file</span>
                      <input id="file-upload" name="file-upload" type="file" className="sr-only" onChange={(e) => setFile(e.target.files?.[0] || null)} required />
                    </label>
                    <p className="pl-1">or drag and drop</p>
                  </div>
                  <p className="text-xs leading-5 text-slate-500 dark:text-slate-400">PDF, TXT, DOCX up to 10MB</p>
                  {file && <p className="mt-2 text-sm font-medium text-slate-900 dark:text-slate-200">Selected: {file.name}</p>}
                </div>
              </div>
            </div>
          </div>

          {!courses?.length && (
            <div className="rounded-xl border border-orange-200 bg-orange-50 p-3 text-sm font-medium text-orange-800 dark:border-orange-900/50 dark:bg-orange-900/10 dark:text-orange-300">
              Create a course before adding material.
            </div>
          )}
          {uploadMaterial.isError && (
            <div className="rounded-xl border border-orange-200 bg-orange-50 p-3 text-sm font-medium text-orange-800 dark:border-orange-900/50 dark:bg-orange-900/10 dark:text-orange-300">
              Material upload failed. Check that the backend is running and try again.
            </div>
          )}

          <div className="flex items-center justify-end gap-3 border-t border-slate-100 pt-5 dark:border-slate-800">
            <Button type="button" variant="secondary" onClick={() => setIsCreateOpen(false)}>
              Cancel
            </Button>
            <Button type="submit" variant="primary" disabled={uploadMaterial.isPending || !courses?.length || !file}>
              {uploadMaterial.isPending ? "Uploading..." : "Upload Material"}
            </Button>
          </div>
        </form>
      </Modal>
    </div>
  );
}
