import { api } from "./api";

const RENEW_TOKEN_AFTER = 8 * 60 * 1000;
let streamToken: { value: string; issuedAt: number } | undefined;

/** Long replies stream straight from the backend, using a token that lasts ten minutes. */
export async function getStreamToken() {
  if (!streamToken || Date.now() - streamToken.issuedAt > RENEW_TOKEN_AFTER) {
    const { token } = await api<{ token: string }>("tokens/stream", {
      method: "POST",
    });
    streamToken = { value: token, issuedAt: Date.now() };
  }
  return streamToken.value;
}
