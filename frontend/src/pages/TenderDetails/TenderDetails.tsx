import { useLocation, useNavigate, useParams } from "react-router-dom";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { ArrowLeft, ExternalLink, FileText } from "lucide-react";
import { TenderDetailSection, TenderMetadata } from "@/lib/types/tenderiq.types";

export default function TenderDetails() {
  const navigate = useNavigate();
  const { state } = useLocation();
  const { id } = useParams();

  // Handle case where user refreshes page and loses state
  if (!state) {
    return (
      <div className="p-8 text-center space-y-4">
        <h2 className="text-xl font-bold">No Data Found</h2>
        <p className="text-muted-foreground">Please select a tender from the list to view details.</p>
        <Button onClick={() => navigate("/tenderiq")}>Back to List</Button>
      </div>
    );
  }

  const { tenderDetails, tenderMetadata } = state as { 
    tenderDetails: { [key: string]: TenderDetailSection },
    tenderMetadata: TenderMetadata
  };

  return (
    <div className="container mx-auto p-6 space-y-6 animate-in fade-in duration-500">
      {/* Header Area */}
      <div className="flex items-start gap-4 mb-6 border-b pb-4">
        <Button variant="ghost" size="icon" onClick={() => navigate(-1)}>
          <ArrowLeft className="h-5 w-5" />
        </Button>
        <div className="flex-1">
          <h1 className="text-2xl font-bold text-gray-900">{tenderMetadata.title}</h1>
          <div className="flex gap-4 mt-2 text-sm text-muted-foreground">
            <span>ID: <span className="font-mono text-gray-700">{id}</span></span>
            <span>•</span>
            <span>{tenderMetadata.state}</span>
          </div>
        </div>
        {tenderMetadata.url && (
            <Button variant="outline" size="sm" onClick={() => window.open(tenderMetadata.url, '_blank')}>
                Original Source <ExternalLink className="ml-2 h-4 w-4"/>
            </Button>
        )}
      </div>

      {/* Dynamic Containers Loop */}
      <div className="grid gap-6">
        {Object.entries(tenderDetails).map(([sectionName, sectionData]) => (
          <Card key={sectionName} className="shadow-sm border-l-4 border-l-primary/20">
            <CardHeader className="bg-gray-50/50 pb-3">
              <CardTitle className="text-lg font-semibold text-primary capitalize flex items-center gap-2">
                <FileText className="h-4 w-4" />
                {sectionName}
              </CardTitle>
            </CardHeader>
            <CardContent className="p-6 pt-4">
              {/* Logic to handle "Files" section differently from text data */}
              {sectionName.toLowerCase() === "files" && sectionData["files"] && Array.isArray(sectionData["files"]) ? (
                 <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
                    {(sectionData["files"] as any[]).map((file, idx) => (
                      <a 
                        key={idx}
                        href={file.link}
                        target="_blank"
                        rel="noreferrer"
                        className="flex items-center p-3 rounded-lg border bg-white hover:bg-gray-50 hover:border-primary transition-colors group"
                      >
                        <div className="bg-blue-100 p-2 rounded-md mr-3 group-hover:bg-blue-200">
                          <FileText className="h-4 w-4 text-blue-700" />
                        </div>
                        <span className="text-sm font-medium text-gray-700 truncate">{file.name}</span>
                      </a>
                    ))}
                 </div>
              ) : (
                /* Standard Key-Value Grid for other sections */
                <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-y-4 gap-x-8">
                  {Object.entries(sectionData).map(([key, value]) => {
                    // Skip complex nested objects (like the 'files' array inside the Files object) to avoid rendering errors
                    if (typeof value === 'object') return null;
                    
                    return (
                      <div key={key} className="break-words">
                        <dt className="text-xs font-medium text-muted-foreground uppercase tracking-wider mb-1">
                          {key.replace(/_/g, " ")}
                        </dt>
                        <dd className="text-sm font-medium text-gray-900 bg-gray-50/50 p-2 rounded-md">
                          {value ? String(value) : "N/A"}
                        </dd>
                      </div>
                    );
                  })}
                </div>
              )}
            </CardContent>
          </Card>
        ))}
      </div>
    </div>
  );
}