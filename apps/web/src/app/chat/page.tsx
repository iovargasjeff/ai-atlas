import { PageHeading } from "@/components/atlas-ui";
import { ChatForm } from "@/features/chat/ChatForm";

export const metadata = {title: "Chat con fuentes"};

export default function ChatPage() {
  return <>
    <PageHeading title="Chat con fuentes">Consulta fechas, licencias y características respaldadas por el catálogo.</PageHeading>
    <ChatForm/>
  </>;
}
