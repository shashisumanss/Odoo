declare module "models" {
    export interface Thread {
        fetchThreadData: (requestList: string[], fetchParams: Object) => Promise<void>;
    }
}
