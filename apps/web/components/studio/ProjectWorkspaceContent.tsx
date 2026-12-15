import { Badge, EmptyState, Inspector, MediaCard, MediaGrid, ProcessingCard } from "@techlit/ui";
import { elementReferences, mediaItems } from "@/lib/studio-mock";

export function ProjectWorkspaceContent() {
  return (
    <div style={{ display: "grid", gap: 16 }}>
      <div style={{ alignItems: "center", display: "flex", justifyContent: "space-between", gap: 12 }}>
        <div>
          <h1 style={{ margin: 0 }}>Test Ad</h1>
          <p style={{ color: "var(--techlit-text-muted)", margin: "4px 0 0" }}>
            Project Constitution locked · Pilot scene ready · Local execution
          </p>
        </div>
        <Badge tone="success">Private project</Badge>
      </div>
      <MediaGrid>
        {mediaItems.slice(0, 3).map((item) => (
          <MediaCard aspect={item.kind as "image" | "video" | "audio"} key={item.id} label={item.label} title={item.title} />
        ))}
        <ProcessingCard description="Ref2VA candidate queued for cloud execution." title="Processing shot S045B" />
      </MediaGrid>
      <EmptyState
        action={<Badge tone="accent">Use @ to add approved Elements</Badge>}
        description="Attach @char_Maya_v1, @loc_Boardwalk_Day_v2, or @prop_Driftline_v1 and generate a sealed shot."
        title="Compose the next shot"
      />
      <Inspector
        author="TechLIT Director"
        details={[
          { label: "Feature", value: "Cinema Studio Video" },
          { label: "Route", value: "MiniMax H3 Ref2VA" },
          { label: "Duration", value: "5s" },
          { label: "Aspect", value: "16:9" },
          { label: "Sound", value: "On" },
          { label: "State", value: "Review required" }
        ]}
        edit={
          <div className="techlit-menu">
            <button type="button">Edit video</button>
            <button type="button">Extend</button>
            <button type="button">Trim</button>
            <button type="button">Reframe</button>
            <button type="button">Upscale</button>
          </div>
        }
        info={
          <div style={{ display: "flex", flexWrap: "wrap", gap: 8 }}>
            {elementReferences.map((element) => (
              <Badge key={element.id}>{element.label}</Badge>
            ))}
          </div>
        }
        prompt="@char_Maya_v1 sits at the counter of @loc_Boardwalk_Day_v2, holding one @prop_Driftline_v1 in her hand, takes a slow sip and smiles at the camera. Slow zoom in."
        title="Shot inspector"
      />
    </div>
  );
}
