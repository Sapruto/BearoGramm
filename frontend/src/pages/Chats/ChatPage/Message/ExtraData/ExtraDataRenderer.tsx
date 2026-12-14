import type { MessageDataEntity } from "@/shared/api/messages";
import MediaRenderer from "./MediaRenderer";
import PollRenderer from "./Poll/PollRenderer";

type Props = {
    extraData: MessageDataEntity;
}

const ExtraDataRenderer = ({ extraData }: Props) => {
    switch (extraData.extra_data_type) {
        case 'media':
            return <MediaRenderer media={extraData.payload} />
        case 'poll':
            return <PollRenderer messageUUID={extraData.message_uuid} poll={extraData.payload} />
    }

    return (<div>unsupported extra data type</div>)
}

export default ExtraDataRenderer