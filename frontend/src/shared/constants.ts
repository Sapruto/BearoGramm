export const MAX_FILE_SIZE = 50 * 1024 * 1024;
export const EXCEEDS_MAX_FILE_SIZE_MESSAGE = (filename: string) => `"${filename}" exceeds the ${MAX_FILE_SIZE / 1024 / 1024}MB size limit`;