export async function postAtlas<T>(operation: "chat" | "compare", body: unknown): Promise<T> {
  const response = await fetch("/api/atlas/" + operation, {
    method:"POST", headers: {"content-type": "application/json"}, body: JSON.stringify(body),
  });
  const result = await response.json();
  if (!response.ok) {
    throw new Error(typeof result?.message === "string" ? result.message : "No se pudo completar la solicitud.");
  }
  return result as T;
}
