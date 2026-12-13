#property copyright "BUY/SELL Desktop Controller"
#property version   "1.00"

#include <Trade/Trade.mqh>

input string BridgeToken = "";
input string TerminalID = "BUY-TERMINAL";
input string ExpectedLogin = "";
input string ExpectedServer = "";
input long   ApplicationMagic = 5106001;
input int    PollSeconds = 2;

string ServerUrl = "http://127.0.0.1:8765";
string lastCommandId = "";
CTrade trade;

string JsonStringValue(string json, string key) {
   string needle = "\"" + key + "\":";
   int pos = StringFind(json, needle);
   if(pos < 0) return "";
   pos += StringLen(needle);
   while(pos < StringLen(json) && (StringGetCharacter(json,pos)==' ' || StringGetCharacter(json,pos)=='\t')) pos++;
   if(StringGetCharacter(json,pos)=='"') {
      pos++;
      int end = StringFind(json, "\"", pos);
      if(end < 0) return "";
      return StringSubstr(json, pos, end-pos);
   }
   int end = pos;
   while(end < StringLen(json)) {
      ushort c = StringGetCharacter(json,end);
      if(c==',' || c=='}' || c==']') break;
      end++;
   }
   string value = StringSubstr(json,pos,end-pos);
   StringTrimLeft(value);
   StringTrimRight(value);
   return value;
}

bool AuthorizedPost(string path, string body, string &response) {
   string headers = "Authorization: Bearer " + BridgeToken + "\r\nContent-Type: application/json\r\n";
   char data[]; char result[];
   StringToCharArray(body,data,0,StringLen(body),CP_UTF8);
   ArrayResize(data,StringLen(body));
   ResetLastError();
   int status = WebRequest("POST", ServerUrl+path, headers, 3000, data, result, headers);
   response = CharArrayToString(result);
   return status >= 200 && status < 300;
}

string PositionJson() {
   string out = "[";
   int count = 0;
   for(int i=PositionsTotal()-1;i>=0;i--) {
      ulong ticket = PositionGetTicket(i);
      if(ticket == 0 || !PositionSelectByTicket(ticket)) continue;
      if((long)PositionGetInteger(POSITION_MAGIC) != ApplicationMagic) continue;
      if(count > 0) out += ",";
      string type = (PositionGetInteger(POSITION_TYPE)==POSITION_TYPE_BUY) ? "BUY":"SELL";
      out += "{\"ticket\":\""+IntegerToString((long)ticket)+"\",\"type\":\""+type+
             "\",\"symbol\":\""+PositionGetString(POSITION_SYMBOL)+"\",\"volume\":"+DoubleToString(PositionGetDouble(POSITION_VOLUME),2)+
             ",\"price_open\":"+DoubleToString(PositionGetDouble(POSITION_PRICE_OPEN),5)+
             ",\"profit\":"+DoubleToString(PositionGetDouble(POSITION_PROFIT),2)+"}";
      count++;
   }
   out += "]";
   return out;
}

bool ReportStatus(string commandId, string state, string error) {
   string login = IntegerToString((long)AccountInfoInteger(ACCOUNT_LOGIN));
   string server = AccountInfoString(ACCOUNT_SERVER);
   string symbol = "";
   string brokerSymbol = "";
   // The desktop applies the command symbol and reports availability here.
   symbol = "";
   brokerSymbol = symbol;
   bool connected = (bool)TerminalInfoInteger(TERMINAL_CONNECTED);
   string body = "{\"terminal_id\":\""+TerminalID+"\",\"role\":\"BUY\",\"login\":\""+login+
                 "\",\"server\":\""+server+"\",\"connected\":"+ (connected ? "true":"false")+
                 ",\"trade_allowed\":"+ (TerminalInfoInteger(TERMINAL_TRADE_ALLOWED) ? "true":"false")+
                 ",\"balance\":"+DoubleToString(AccountInfoDouble(ACCOUNT_BALANCE),2)+
                 ",\"equity\":"+DoubleToString(AccountInfoDouble(ACCOUNT_EQUITY),2)+
                 ",\"profit\":"+DoubleToString(AccountInfoDouble(ACCOUNT_PROFIT),2)+
                 ",\"margin\":"+DoubleToString(AccountInfoDouble(ACCOUNT_MARGIN),2)+
                 ",\"free_margin\":"+DoubleToString(AccountInfoDouble(ACCOUNT_FREEMARGIN),2)+
                 ",\"margin_level\":"+DoubleToString(AccountInfoDouble(ACCOUNT_MARGIN_LEVEL),2)+
                 ",\"positions\":"+PositionJson();
   if(commandId != "") body += ",\"command_id\":\""+commandId+"\",\"state\":\""+state+"\",\"error\":\""+error+"\"";
   body += "}";
   string response;
   return AuthorizedPost("/report",body,response);
}

bool CloseManagedPositions(string symbol) {
   bool allClosed = true;
   for(int i=PositionsTotal()-1;i>=0;i--) {
      ulong ticket = PositionGetTicket(i);
      if(ticket==0 || !PositionSelectByTicket(ticket)) continue;
      if((long)PositionGetInteger(POSITION_MAGIC)!=ApplicationMagic) continue;
      if(symbol != "" && PositionGetString(POSITION_SYMBOL)!=symbol) continue;
      if(!trade.PositionClose(ticket)) allClosed=false;
   }
   return allClosed;
}

void ExecuteCommand(string commandJson) {
   string id = JsonStringValue(commandJson,"id");
   if(id == "" || id == lastCommandId) return;
   lastCommandId = id;
   string action = JsonStringValue(commandJson,"action");
   string symbol = JsonStringValue(commandJson,"symbol");
   string role = JsonStringValue(commandJson,"role");
   if(role != "BUY") { ReportStatus(id,"REJECTED","Terminal is assigned as BUY but received a non-BUY command"); return; }
   if(ExpectedLogin != "" && AccountInfoInteger(ACCOUNT_LOGIN)!=StringToInteger(ExpectedLogin)) {
      ReportStatus(id,"REJECTED","Account login does not match the configured BUY account"); return;
   }
   if(ExpectedServer != "" && AccountInfoString(ACCOUNT_SERVER)!=ExpectedServer) {
      ReportStatus(id,"REJECTED","Broker server does not match the configured BUY account"); return;
   }
   if(action=="close_managed") {
      bool closed = CloseManagedPositions(symbol);
      ReportStatus(id,closed?"CONFIRMED":"FAILED",closed?"":"One or more managed positions could not be closed");
      return;
   }
   double volume = (double)StringToDouble(JsonStringValue(commandJson,"volume"));
   long deviation = (long)StringToInteger(JsonStringValue(commandJson,"deviation"));
   long magic = (long)StringToInteger(JsonStringValue(commandJson,"magic"));
   if(!SymbolSelect(symbol,true)) { ReportStatus(id,"REJECTED","Symbol is unavailable"); return; }
   double minv=SymbolInfoDouble(symbol,SYMBOL_VOLUME_MIN), maxv=SymbolInfoDouble(symbol,SYMBOL_VOLUME_MAX), step=SymbolInfoDouble(symbol,SYMBOL_VOLUME_STEP);
   if(volume < minv || volume > maxv || (volume-minv)/step != floor((volume-minv)/step)) {
      ReportStatus(id,"REJECTED","Lot size is outside broker volume limits or volume step"); return;
   }
   MqlTradeRequest request; MqlTradeResult result;
   ZeroMemory(request); ZeroMemory(result);
   request.action=TRADE_ACTION_DEAL;
   request.symbol=symbol;
   request.volume=volume;
   request.type=ORDER_TYPE_BUY;
   request.deviation=(ulong)deviation;
   request.magic=(magic>0?magic:ApplicationMagic);
   request.type_filling=ORDER_FILLING_FOK;
   request.price=SymbolInfoDouble(symbol,SYMBOL_ASK);
   if(!OrderSend(request,result)) {
      ReportStatus(id,"FAILED","OrderSend failed: "+IntegerToString((int)GetLastError()));
   } else if(result.retcode!=TRADE_RETCODE_DONE && result.retcode!=TRADE_RETCODE_PLACED) {
      ReportStatus(id,"REJECTED","Broker rejected: "+IntegerToString((int)result.retcode));
   } else {
      ReportStatus(id,"CONFIRMED",""); 
   }
}

int OnInit() {
   EventSetTimer(PollSeconds);
   ReportStatus("","", "");
   return INIT_SUCCEEDED;
}

void OnTimer() {
   if(BridgeToken=="") return;
   string body="{\"terminal_id\":\""+TerminalID+"\"}";
   string response;
   if(!AuthorizedPost("/poll",body,response)) { ReportStatus("","UNKNOWN","Local service unreachable"); return; }
   string command = JsonStringValue(response,"command");
   // A null command is returned with no id.
   if(command!="null" && command!="") {
      string id=JsonStringValue(command,"id");
      if(id!="") ExecuteCommand(response);
   }
   ReportStatus("","","");
}
