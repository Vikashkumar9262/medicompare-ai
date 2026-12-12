export async function api(path, options) {
    const response = await fetch(path, options);

    const data = await response.json().catch(() => ({}));

    if (!response.ok) {
        let message = `HTTP ${response.status}`;

        if (typeof data.detail === "string") {
            message = data.detail;
        } else if (Array.isArray(data.detail)) {
            message = data.detail.map(error =>
                `${(error.loc || []).join(".")}: ${error.msg}`
            ).join("; ");
        }

        console.error("API validation error:", data);

        throw new Error(message);
    }

    return data;
}

export const search = (q, demo) =>
    api(`/api/medicines?q=${encodeURIComponent(q)}&demo=${demo}`);

export const compare = (id, units) =>
    api(`/api/alternatives/${id}?units=${units}`);
