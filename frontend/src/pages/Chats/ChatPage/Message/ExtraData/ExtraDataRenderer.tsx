import type { MessageDataEntity } from "@/shared/api/messages";
import MediaRenderer from "./MediaRenderer";
import PollRenderer from "./PollRenderer";

type Props = {
    extraData: MessageDataEntity;
}

const ExtraDataRenderer = ({ extraData }: Props) => {
    switch (extraData.extra_data_type) {
        case 'media':
            return <MediaRenderer media={extraData.payload} />
        case 'poll':
            // TODO: actually vote???
            return <PollRenderer poll={extraData.payload} onVote={(x) => console.log("voted", x)} />
    }

    return (<div>unsupported extra data type</div>)
}

export default ExtraDataRenderer