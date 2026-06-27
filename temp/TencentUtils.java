/**
 * Project Name: tsquant-service-invest
 * File Name: TencentUtils.java
 * Package Name: cn.tsquant.invest.util
 * Date: 2024/01/08 09:36:30 +0800
 * Copyright (c) 2022-2024,  LIEBIN ZHENG All Rights Reserved.
 *
 */

package cn.tsquant.invest.data.utils;

import static cn.tsquant.core.constant.AppConstant.WF1;
import static cn.tsquant.core.constant.AppConstant.YB;
import static cn.tsquant.core.constant.CommConstant.COMMA;

import java.math.BigDecimal;
import java.math.RoundingMode;
import java.util.ArrayList;
import java.util.Collections;
import java.util.Date;
import java.util.List;

import cn.hutool.core.date.DateUtil;
import cn.hutool.core.util.RandomUtil;
import cn.hutool.http.HttpRequest;
import cn.hutool.http.HttpUtil;
import cn.hutool.log.StaticLog;
import cn.tsquant.core.constant.AppConstant;
import cn.tsquant.core.constant.DateFormat;
import cn.tsquant.core.enums.Exchange;
import cn.tsquant.core.enums.Period;
import cn.tsquant.core.enums.SecType;
import cn.tsquant.core.utils.CalculateUtilis;
import cn.tsquant.core.utils.ReplaceUtil;
import cn.tsquant.model.data.Kline;
import cn.tsquant.model.data.Quotation;

/**
 * Description: 腾讯证券API工具. <br/>
 * 
 * <br/>
 * Date: 2024/01/08 09:36:30 <br/>
 * @author liebin.zheng
 */
public class TencentUtils {
	
	/**
	 * 最新行情
	 * https://web.sqt.gtimg.cn/q=sh600011?r=0.3757249333765812
	 * https://web.sqt.gtimg.cn/utf8/q=sh600011,sz000415,sz159949,bj430090,sz000001,sh600000&r=0.8293720476419841
	 */
	public static final String LAST_QUOTE_URL = "https://web.sqt.gtimg.cn/utf8/q=CODELIST?r=";
	
	public static String reqQuotationByTencentApi(String codeList) {
		String url = LAST_QUOTE_URL.replaceAll("CODELIST", codeList) + RandomUtil.randomDouble();
//		StaticLog.info(url);
		HttpRequest req = HttpUtil.createGet(url);
		cn.hutool.http.HttpResponse res = null;
		try {
			res = req.timeout(2000).execute();
		} catch (Exception e) {
			try {
				res = req.timeout(5000).execute();
			} catch (Exception e1) {
				StaticLog.error(e1);
			}
		}
		if(res != null && res.getStatus() == 200) {
			String result = res.body();
//			StaticLog.info(result);
			return result;
		} else {
			StaticLog.error("ReqQuotationByTencentApi error. res: {}", res);
		}
		return null;
	}
	
	private static List<Quotation> getStockQuotationList(String jsResult) {
		
		List<Quotation> list = new ArrayList<>();
		try {
			if(jsResult != null) {
				String[] lines = ReplaceUtil.replaceAllSpace(jsResult).split(";");
				for(String line : lines) {
					Quotation q = generateStockQuotation(line);
					initStockQuotation(q);
					list.add(q);
				}
			}
		} catch (Exception e) {
			StaticLog.error("error convertToQuotation: {}", jsResult);
			StaticLog.error(e);
		}
		return list;
	}
	
	public static Quotation generateStockQuotation(String line) {
		return convertStockQuotation(line);
	}
	
	public static void initStockQuotation(Quotation q) {
		
		if(q.getPreAverage() == null || q.getPreAverage().compareTo(BigDecimal.ZERO) == 0) {
			
			Kline lk = LastKlineUtil.getLastDayKLine(q.getExchange(), Period.d, q.getSecCode());
			if(lk != null) {
				q.setPreAverage(lk.getAverage());
				q.setPrePreClose(lk.getPreClose());
    			q.setPrePreAverage(lk.getPreAverage());
			}
		}
		
		KlineCalculateUtils.resetHighestAndLowest(q);
		KlineCalculateUtils.calculateAveragePrice(q);
		KlineCalculateUtils.calculateAndUpdateChangeValue(q);
		KlineCalculateUtils.calculateAndUpdateVibrateValue(q);
		KlineCalculateUtils.calculateHoldingInfoByTurnoverRate(q);
	}
	
	/**
	 * 第3位为收盘价、第3位为最新价
	 */
	private static Quotation convertStockQuotation(String line) {
		
//		v_sh600011="1~华能国际~600011~最新8.63~昨8.73~开8.68~量543957~217608~326349~
//		8.62~2659~8.61~1622~8.60~1247~8.59~1950~8.58~2852~8.63~103~8.64~478~8.65~1127
//		~8.66~416~8.67~479~~20240227155922~-0.10~-1.15~32最高8.79~33最低8.55~8.63/543957/469062824
//		~543957~46906~38换手0.49~14.86~39~8.79~8.55~2.75~949.10
//		~1354.75~2.35~9.60~7.86~1.07~7727~8.62~8.09~52-18.34~54~55~0.27~57成交额46906.2824~0.0000~0~ ~GP-
//		A~12.08~-3.58~0.00~6.63~1.70~10.55~6.90~0.94~7.07~16.62~10997709919~
//		15698093359~59.75~-15.72~10997709919~~~10.50~0.35~~CNY~0~___D__F__N~8.56~3939"; 
//
//		最新8.63 -0.10 -1.15%
//		今开：	8.68	最高：	8.79	涨停：	9.60	换手：	0.49%	成交量：	54.40万	市盈(动)：	8.09	总市值：	1355亿
//		昨收：	8.73	最低：	8.55	跌停：	7.86	量比：	1.07	成交额：	4.691亿	市净：	2.35	流通市值：	949.1亿

		//"51~北路智控~301195~34.16~31.39~35.88~71572~32793~38779~34.15~10~34.10~44~34.08~2~34.07~2~34.05~31~34.16~35~34.17~112~34.18~25~34.19~26~34.20~164~~20260525161427~2.77~8.82~36.98~33.95~34.16/71572/252935942~71572~25294~8.16~33.17~~36.98~33.95~9.65~29.95~45.12~1.83~37.67~25.11~6.16~-273~35.34~42.44~29.80~~~1.26~25293.5942~0.0000~0~AR~GP-A-CYB~-1.07~8.82~1.90~5.51~4.68~41.90~29.85~3.74~4.62~-5.43~87689828~132069840~-60.53~-9.22~87689828~~~-1.13~0.41~~CNY~0~~34.30~-62~
		//"62~海菲曼~920183~39.11~41.00~40.86~10674~5417~5256~39.11~38~39.10~5~39.08~248~38.88~33~38.87~2~39.12~10~39.13~13~39.16~11~39.19~5~39.27~9~~20260525153443~-1.89~-4.61~41.18~38.60~39.11/10674/42177664~10674~4217.77~9.49~25.60~~41.18~38.60~6.29~4.40~19.15~4.45~53.30~28.70~0.81~278~39.52~25.46~25.59~~~~4217.7664~0.0000~0~~GP~109.03~-13.65~0.00~15.60~14.25~63.50~35.05~-12.47~-1.11~109.03~11249827~48952000~74.33~109.03~11249827~~~109.03~0.08~~CNY~0~~0.00~0
		//"1~科创100ETF华泰柏瑞~588880~1.850~1.790~1.790~101069~51175~49894~1.850~58~1.849~1082~1.847~1138~1.846~553~1.845~1300~1.852~173~1.853~168~1.854~66~1.855~240~1.856~1659~~20260525161459~0.060~3.35~1.857~1.788~1.850/101069/18502546~101069~1850~9.87~~~1.857~1.788~3.85~1.89~1.89~0.00~2.148~1.432~1.29~1825~1.831~~~~~~1850.2546~0.0000~0~~ETF~37.14~5.23~~~~1.888~0.904~4.76~16.13~23.25~102368000~102368000~28.35~54.68~102368000~-0.08~1.8514~101.97~-0.16~1.8497~CNY~0~___D__F__N~1.857~-2276~
		
		//"51~北路智控~301195~34.16~31.39~35.88~71572~32793~38779~34.15
		//~10~34.10~44~34.08~2~34.07~2~34.05~31~34.16~35~34.17
		//~112~34.18~25~34.19~26~34.20~164~~20260525161427~2.77~8.82~36.98~33.95
		//~34.16/71572/252935942~71572~25294~8.16~33.17~~36.98~33.95~9.65~29.95~45.12
		//~1.83~37.67~25.11~6.16~-273~35.34~42.44~29.80~~~1.26~25293.5942~0.0000~0
		//~AR~GP-A-CYB~-1.07~8.82~1.90~5.51~4.68~41.90~29.85~3.74~4.62~-5.43
		//~87689828~132069840~-60.53~-9.22~87689828~~~-1.13~0.41~~CNY~0~~34.30~-62~
		
		//301195 34.16 +2.77 +8.82%  
		//昨 收:31.39  今 开:35.88  最 高:36.98  最 低:33.95  成交量:71572手  成交额:25294万  
		//总市值:45.1亿  流通市值:29.9亿  换手率:8.16%  市净率:1.83  振 幅:9.65%  市盈率:33.17
		
		//"1~科创100ETF华泰柏瑞~588880~1.850~1.790~1.790~101069~51175~49894~1.850
		//~58~1.849~1082~1.847~1138~1.846~553~1.845~1300~1.852~173~1.853~168~1.854~66~1.855~240~1.856~1659
		//~~20260525161459~0.060~3.35~1.857~1.788~1.850/101069/18502546~101069~1850~9.87
		//~~~1.857~1.788~3.85~1.89~1.89~0.00~2.148~1.432~1.29~1825~1.831~~~
		//~~~1850.2546~0.0000~0~~ETF~37.14~5.23~~~~1.888~0.904~4.76~16.13~23.25
		//~102368000~102368000~28.35~54.68~102368000~-0.08~1.8514~101.97~-0.16~1.8497~CNY~0~___D__F__N~1.857~-2276~
		
		//588880 1.850 +0.060  +3.35%  
		//单位净值：1.8497  今 开：1.790  最 高：1.857  成交量：10.11万手  累计净值：1.8497  昨 收：1.790  最 低：1.788  
		//成交额：1850.00万  净值日期：2026-05-25  折溢价率：-0.08%  基金规模：1.89亿  交易状态：场内交易
		
		String data = line.substring(line.indexOf("\""), line.lastIndexOf("\""));
		String[] d = data.split("~");
		
		String secCode = d[2];
		
		int dtIdx,pIdx,oIdx,hIdx,lIdx,cIdx,aIdx,pcIdx,hvIdx,tvIdx,taIdx,trIdx;
		
		boolean needToResetVolume = false;
		Exchange ex = SecCodeUtils.getExchange(secCode);
		if(secCode.startsWith("688")) {
			needToResetVolume = true;
			dtIdx = 30;  
			pIdx = 3; oIdx = 5; hIdx = 33; lIdx = 34; cIdx = 3; aIdx = 0; //9 or 27
			pcIdx = 4; hvIdx = 72; tvIdx = 36; taIdx = 57; trIdx = 38;
		} else {
			dtIdx = 30;  
			pIdx = 3; oIdx = 5; hIdx = 33; lIdx = 34; cIdx = 3; aIdx = 0; //9 or 27
			pcIdx = 4; hvIdx = 72; tvIdx = 36; taIdx = 57; trIdx = 38;
		}
		
//		String dateStr = ReplaceUtil.toPureDateFormatStr(d[dtIdx] + d[tiIdx]);
//		Date quotationDate = DateUtil.parse(dateStr, DateFormat.DATE_FORMAT_SECOND);
		String dateStr = d[dtIdx];
		Date quotationDate = DateUtil.parse(dateStr);
		
		boolean isStock = StockInfoUtils.isStock(secCode);
		
		Quotation q = new Quotation();
//		String date = d[d.length - 3] + " " +  d[d.length - 2];
//		q.setLogDate(DateUtil.parse(date));
		q.setDate(quotationDate);
		q.setExchange(ex);
		q.setSecType(isStock ? SecType.s : SecType.d);
		q.setSecCode(secCode);
		q.setName(d[1]);
		q.setPrice(BigDecimal.valueOf(Double.valueOf(d[pIdx])));
		q.setOpen(BigDecimal.valueOf(Double.valueOf(d[oIdx])));
		q.setHighest(BigDecimal.valueOf(Double.valueOf(d[hIdx])));
		q.setLowest(BigDecimal.valueOf(Double.valueOf(d[lIdx])));
		q.setClose(BigDecimal.valueOf(Double.valueOf(d[cIdx])));
		q.setPreClose(BigDecimal.valueOf(Double.valueOf(d[pcIdx])));
		
		q.setHoldingVolume(BigDecimal.valueOf(Long.valueOf(d[hvIdx])).divide(YB, 4, RoundingMode.HALF_UP));
		
		if(needToResetVolume) {
			q.setTurnoverVolume(BigDecimal.valueOf(Long.valueOf(d[tvIdx])).divide(YB, 0, RoundingMode.HALF_UP));
		} else {
			q.setTurnoverVolume(BigDecimal.valueOf(Long.valueOf(d[tvIdx])));
		}
		q.setTurnoverAmount(BigDecimal.valueOf(Double.valueOf(d[taIdx])).divide(WF1, 0, RoundingMode.HALF_UP));
		q.setTurnoverRate(BigDecimal.valueOf(Double.valueOf(d[trIdx])).divide(YB, 4, RoundingMode.HALF_UP));
		
		BigDecimal hl = q.getHighest().add(q.getLowest());
		int scale = hl.scale();
		q.setMiddle(hl.divide(AppConstant.TWO, scale, RoundingMode.DOWN));
		
		KlineCalculateUtils.calculateAveragePrice(q);
		
		return q;
	}
	
//	public static List<Quotation> getLastFutureQuotation(String[] secCodes) {
//		
//		//"nf_AU2404,nf_RM2405,nf_OI2405,nf_rm2405";
//		if(secCodes == null || secCodes.length == 0) {
//			return Collections.emptyList();
//		}
//		StringBuffer params = new StringBuffer();
//		int last = secCodes.length - 1;
//		for(int i=0; i<secCodes.length; i++) {
//			params.append("nf_" + secCodes[i]);
//			if(i < last) {
//				params.append(",");
//			}
//		}
//		return convertToQuotation(SecType.f, secCodes, reqQutationByTencentApi(params.toString()));
//	}
	
	public static List<Quotation>  getLastStockQuotation(String[] secCodes) {
		
		//"sz000001,sh600010,sz159949,sh512660,sh512170,bj430090";
		if(secCodes == null || secCodes.length == 0) {
			return null;
		}
		StringBuffer params = new StringBuffer();
		int last = secCodes.length - 1;
		for(int i=0; i<secCodes.length; i++) {
			String secCode = secCodes[i];
			Exchange ex = SecCodeUtils.getExchange(secCode);
			if(ex == Exchange.none) {
				continue;
			}
			params.append(ex.getPrefix() + secCode);
			if(i < last) {
				params.append(",");
			}
		}
		
		return getStockQuotationList(reqQuotationByTencentApi(params.toString()));
		
	}
	
	public static List<Quotation>  getLastStockQuotation(String secCodeArr) {
		
		return getLastStockQuotation(secCodeArr.split(COMMA));
	}

}

