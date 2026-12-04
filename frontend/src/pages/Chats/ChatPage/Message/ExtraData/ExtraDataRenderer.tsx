import type { MessageDataEntity } from "@/shared/api/messages";
import MediaRenderer from "./MediaRenderer";

type Props = {
    extraData: MessageDataEntity;
}

const ExtraDataRenderer = ({ extraData }: Props) => {
    switch (extraData.extra_data_type) {
        case 'media':
            return <MediaRenderer media={extraData.payload} />
    }

    return (<div>unsupported extra data type</div>)
}

export default ExtraDataRenderer