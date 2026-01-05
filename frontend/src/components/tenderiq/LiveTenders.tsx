import { useState, useEffect } from "react";
import { useNavigate } from "react-router-dom";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { ScrapedTender } from "@/lib/types/tenderiq.types";

// IMPORT LOCAL JSON DATA
import localData from "../tenderiq/2025-12-06.json"; // Ensure file exists here

const LiveTenders = () => {
  const navigate = useNavigate();
  const [tenders, setTenders] = useState<ScrapedTender[]>([]);

  // Load data ONCE when component mounts
  useEffect(() => {
    console.log("Loading local JSON data...");

    // 1. Check if the imported data is an Array (Direct list)
    if (Array.isArray(localData)) {
      setTenders(localData as unknown as ScrapedTender[]);
    } 
    // 2. Check if it's an Object with a 'tenders' property
    else if ((localData as any).tenders) {
      setTenders((localData as any).tenders);
    } 
    else {
      console.error("Unknown JSON structure", localData);
    }
  }, []);

  const handleViewDetails = (tender: ScrapedTender) => {
    // Pass the 'details' part of the JSON to the next screen
    navigate(`/tenderiq/view/${tender.metadata.tender_id}`, { 
      state: { 
        tenderDetails: tender.details, 
        tenderMetadata: tender.metadata 
      } 
    });
  };

  return (
    <div className="space-y-4 p-4">
      <div className="flex justify-between items-center mb-6">
        <h1 className="text-2xl font-bold">Live Tenders (Offline Mode)</h1>
        <Badge variant="outline">Loaded from JSON</Badge>
      </div>
      
      {tenders.length === 0 ? (
        <div className="text-center p-10 text-muted-foreground border rounded-lg bg-gray-50">
          No tenders found. Please check 'src/data/dummy_tenders.json'.
        </div>
      ) : (
        <div className="grid gap-4">
          {tenders.map((tender, index) => (
            <Card key={index} className="hover:shadow-md transition-shadow">
              <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
                <div className="space-y-1">
                  <CardTitle className="text-base font-medium">
                    {tender.metadata?.title || "Untitled Tender"}
                  </CardTitle>
                  <div className="text-sm text-muted-foreground">
                    ID: {tender.metadata?.tender_id}
                  </div>
                </div>
                <Badge variant={tender.metadata?.state ? "default" : "secondary"}>
                  {tender.metadata?.state || "N/A"}
                </Badge>
              </CardHeader>
              <CardContent>
                <div className="grid grid-cols-2 md:grid-cols-4 gap-4 mt-2">
                  <div>
                    <div className="text-sm font-medium text-muted-foreground">Value</div>
                    <div className="font-bold">{tender.metadata?.value || "-"}</div>
                  </div>
                  <div>
                    <div className="text-sm font-medium text-muted-foreground">Due Date</div>
                    <div className="font-bold">{tender.metadata?.due_date || "-"}</div>
                  </div>
                  
                  <div className="col-span-2 flex justify-end items-center">
                    <Button onClick={() => handleViewDetails(tender)}>
                      View Details
                    </Button>
                  </div>
                </div>
              </CardContent>
            </Card>
          ))}
        </div>
      )}
    </div>
  );
};

export default LiveTenders;