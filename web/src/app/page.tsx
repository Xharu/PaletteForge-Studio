import { ArtToExperienceSection } from "@/components/sections/ArtToExperienceSection";
import { CreativeAccessibilitySection } from "@/components/sections/CreativeAccessibilitySection";
import { CreativeCollectionsSection } from "@/components/sections/CreativeCollectionsSection";
import { FinalCtaSection } from "@/components/sections/FinalCtaSection";
import { HeroSection } from "@/components/sections/HeroSection";
import { InteractiveShowcaseSection } from "@/components/sections/InteractiveShowcaseSection";
import { MetricsStrip } from "@/components/sections/MetricsStrip";
import { PrintCollectionSection } from "@/components/sections/PrintCollectionSection";
import { ReferenceStudioSection } from "@/components/sections/ReferenceStudioSection";
import { TechnologySection } from "@/components/sections/TechnologySection";

export default function HomePage() {
  return (
    <main id="contenido" tabIndex={-1} className="flex-1">
      <HeroSection />
      <MetricsStrip />
      <ArtToExperienceSection />
      <CreativeCollectionsSection />
      <InteractiveShowcaseSection />
      <PrintCollectionSection />
      <ReferenceStudioSection />
      <TechnologySection />
      <CreativeAccessibilitySection />
      <FinalCtaSection />
    </main>
  );
}
