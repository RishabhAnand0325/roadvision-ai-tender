export interface TenderMetadata {
  tender_id: string;
  title: string;
  value: string;
  due_date: string;
  state: string;
  url: string;
}

// This allows any key (like "Tender Notice", "Key Dates") with any value structure
export interface TenderDetailSection {
  [key: string]: string | any; 
}

export interface ScrapedTender {
  metadata: TenderMetadata;
  details: {
    [sectionName: string]: TenderDetailSection; 
  };
}