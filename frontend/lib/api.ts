export class ApiError extends Error {
  constructor(
    readonly code: string,
    message: string,
  ) {
    super(message);
  }
}

type RequestOptions = {
  method?: "GET" | "POST" | "PUT" | "PATCH" | "DELETE";
  body?: unknown;
};

/** Calls the API from the browser. Failures become an ApiError with a message to show. */
export async function api<T = void>(
  path: string,
  options: RequestOptions = {},
): Promise<T> {
  const response = await fetch(`/api/${path}`, {
    method: options.method,
    headers: { "content-type": "application/json" },
    body: options.body === undefined ? undefined : JSON.stringify(options.body),
  });
  if (!response.ok) throw await readError(response);
  return response.json().catch(() => undefined);
}

type ErrorBody = {
  error?: { code: string; message: string };
  detail?: { loc: string[]; msg: string }[];
};

export async function readError(response: Response) {
  const data: ErrorBody | undefined = await response
    .json()
    .catch(() => undefined);
  if (data?.error) return new ApiError(data.error.code, data.error.message);
  if (data?.detail?.[0])
    return new ApiError("INVALID_INPUT", describeInvalidField(data.detail[0]));
  return new ApiError("UNKNOWN", "Something went wrong. Please try again.");
}

function describeInvalidField({ loc, msg }: { loc: string[]; msg: string }) {
  const message = msg.replace("Value error, ", "");
  const field = loc.at(-1)!;
  return field === "body"
    ? message
    : `${field[0].toUpperCase()}${field.slice(1)}: ${message}`;
}
