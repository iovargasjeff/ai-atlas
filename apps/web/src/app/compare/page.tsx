import { PageHeading } from "@/components/atlas-ui";
import { CompareForm } from "@/features/comparisons/CompareForm";
import { readModels } from "@/lib/atlas-server";

export const metadata = {title: "Comparar"};
export const dynamic = "force-dynamic";

export default async function ComparePage() {
  const catalog = await readModels(new URLSearchParams({limit: "100", order: "name"}));
  return <>
    <PageHeading title="Comparar modelos">Selecciona de dos a cuatro fichas. Las observaciones se agrupan por unidad y condiciones.</PageHeading>
    <CompareForm options={catalog.items.map(({slug, name, organization}) => ({slug, name, organization}))}/>
  </>;
}
