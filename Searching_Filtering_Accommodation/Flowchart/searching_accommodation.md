flowchart TD
    Start([Starting searching for accommodation]) --> GetInfo[Get required information:<br/> Location:<br/>Ex: Vung Tau<br/> Type: Homestay<br/> Radius: 5km]

    GetInfo --> PrepareServers[Prepare a list of<br/>3 maps servers<br/>in case one fails]

    PrepareServers --> ExpandSearch[Expand search:<br/> Not only Homestay<br/>but also Hotel, Guest<br/>House, Hostel<br/>for more options]

    ExpandSearch --> BuildQuery[Build query for the map:<br/>Find all homestay, hotels, ...<br/>within 5km of Vung Tau<br/>limit to 50 results]

    BuildQuery --> StartLoop{Start trying <br/>each server}

    StartLoop --> TryServer1[Try server #1:<br/>main Overpass API<br/>OpenStreetMap]

    TryServer1 --> SendRequest[Send search request<br/>Wait up to 25 seconds]

    SendRequest --> WaitResponse{How does the server<br/>response}

    WaitResponse --> |Success<br/>data returned| CheckData{Were any<br/>accommodations found?}

    CheckData --> |YES| Success[Result found!<br/>Return the list of<br/>accommodations]
    Success --> End([End])

    CheckData --> |NO| TryNext1[This server returned no<br/>data<br/>Try the next server]

    WaitResponse --> |Too slow<br/>Over 25 seconds| TryNext2[This server is too slow<br/>Try the next server]

    WaitResponse --> |Server busy<br/>or error| Wait[Wait 2 seconds<br/>to avoid spam]
    Wait --> TryNext3[Try the next server]

    TryNext1 --> HasMoreServers{Are there any<br/>servers left?}
    TryNext2 --> HasMoreServers
    TryNext3 --> HasMoreServers

    HasMoreServers --> |YES| TryServer2[Try server #2 or #3]
    TryServer2 --> SendRequest

    HasMoreServers --> |NO| Failed[Cannot perform search<br/>All servers failed<br/>or no data available]

    Failed --> End

    style Success fill:#90EE90
    style Failed fill:#FFB6C1
    style SendRequest fill:#FFE4B5
    style WaitResponse fill:#E0FFFF