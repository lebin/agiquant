/**
 * Project Name: tsquant-service-invest
 * File Name: SinaApiUtils.java
 * Package Name: cn.tsquant.invest.util
 * Date: 2024/01/08 09:27:15 +0800
 * Copyright (c) 2022-2024,  LIEBIN ZHENG All Rights Reserved.
 *
 */

package cn.tsquant.invest.data.utils;

import static cn.tsquant.core.constant.AppConstant.YB;
import static cn.tsquant.core.constant.CommConstant.COMMA;
import static cn.tsquant.core.constant.CommConstant.SINA_PREFIX;
//import static cn.tsquant.core.constant.CommConstant.LINE;

import java.math.BigDecimal;
import java.math.RoundingMode;
import java.util.ArrayList;
import java.util.Arrays;
import java.util.Calendar;
import java.util.Collections;
import java.util.Date;
import java.util.List;

import cn.hutool.core.collection.CollUtil;
import cn.hutool.core.date.DateUtil;
import cn.hutool.http.HttpRequest;
import cn.hutool.http.HttpUtil;
import cn.hutool.log.StaticLog;
import cn.tsquant.core.constant.AppConstant;
import cn.tsquant.core.constant.DateFormat;
import cn.tsquant.core.enums.Exchange;
import cn.tsquant.core.enums.Period;
import cn.tsquant.core.enums.SecType;
import cn.tsquant.core.enums.TradeUnit;
import cn.tsquant.core.utils.CalculateUtilis;
import cn.tsquant.core.utils.ReplaceUtil;
import cn.tsquant.core.utils.TradeDayUtil;
import cn.tsquant.model.data.Fund;
import cn.tsquant.model.data.FutureTemplate;
import cn.tsquant.model.data.Kline;
import cn.tsquant.model.data.Quotation;
import cn.tsquant.model.data.Stock;

/**
 * Description: 新浪API工具. <br/>
 * 
 * <br/>
 * Date: 2024/01/08 09:27:15 <br/>
 * @author liebin.zheng
 */
public class SinaApiUtils {
	
//	/**
//	 * 日线数据接口(周线、年线数据由日线数据计算而得)
//	 * 如：
//	 * http://stock2.finance.sina.com.cn/futures/api/json.php/InnerFuturesNewService.getDailyKLine?symbol=AU2312
//	 * https://stock2.finance.sina.com.cn/futures/api/jsonp.php/var%20_AU23122023_9_16=/InnerFuturesNewService.getDailyKLine?symbol=AU2312&_=2023_9_16
//	 */
//	public static final String KLINE_URL_FOR_D1 = "http://stock2.finance.sina.com.cn/futures/api/json.php/InnerFuturesNewService.getDailyKLine?symbol=";
//	/**
//	 * 60分钟K线接口
//	 * http://stock2.finance.sina.com.cn/futures/api/json.php/InnerFuturesNewService.getFewMinLine?type=60&symbol=AU2312
//	 * https://stock2.finance.sina.com.cn/futures/api/jsonp.php/var%20_AU2312_60_1694856354937=/InnerFuturesNewService.getFewMinLine?symbol=AU2312&type=60
//	 */
//	public static final String KLINE_URL_FOR_MIN60 = "http://stock2.finance.sina.com.cn/futures/api/json.php/InnerFuturesNewService.getFewMinLine?type=60&symbol=";
//	
//	/**
//	 * 分时图
//	 * http://stock2.finance.sina.com.cn/futures/api/json.php/InnerFuturesNewService.getMinLine?symbol=AU2312
//	 * https://stock2.finance.sina.com.cn/futures/api/jsonp.php/var%20t1nf_AU2312=/InnerFuturesNewService.getMinLine?symbol=AU2312
//	 */
//	public static final String MINUTE_CHART_URL = "http://stock2.finance.sina.com.cn/futures/api/json.php/InnerFuturesNewService.getMinLine?symbol=";
	
	/**
	 * 最新行情
	 * http://hq.sinajs.cn/list=nf_AU2312,sz000001,sh600001
	 * https://hq.sinajs.cn/?_=1694857724886/&list=nf_AU2312
	 * 
	 * Http header重要参数：
	 * Referer: https://finance.sina.com.cn/
	 * 
	 * 返回数据参考：
	 * var hq_str_nf_AU2312="黄金2312,023000,470.200,473.120,469.820,0.000,470.880,470.980,470.960,0.000,473.860,5,1,208582.000,81862,沪,
	 * 黄金,2023-09-16,1,,,,,,,,,471.638,0.000,0,0.000,0,0.000,0,0.000,0,0.000,0,0.000,0,0.000,0,0.000,0";
	 */
	public static final String LAST_QUOTE_URL = "http://hq.sinajs.cn/list=";
	
	public static final String SINA_REFERER = "https://finance.sina.com.cn/";
	
	private static final String HEADER_REFERER = "Referer";
	
	private static final String FH = ";";
	
	private static final String SYH = "\"";
	
	private static String reqQuotationBySinaApi(String params) {
		String url = LAST_QUOTE_URL + params;
//		StaticLog.info(url);
		HttpRequest req = HttpUtil.createGet(url);
		req.header(HEADER_REFERER, SINA_REFERER);
//		req.header("X-Forwarded-For", "127.0.0.1");
//		cn.hutool.http.HttpResponse res = req.timeout(5000).execute();
		cn.hutool.http.HttpResponse res = req.timeout(6000).execute();
//		cn.hutool.http.HttpResponse res = req.execute(true);
//		Console.log("status: {}", res.getStatus());
		if(res.getStatus() == 200) {
			String result = res.body();
//			StaticLog.info(result);
			return result;
		} else {
			StaticLog.error("status: {}, {}", res.getStatus(), res.body());
		}
		return null;
	}
	
	private static List<Quotation> convertToQuotation(SecType secType, String[] secCodes, String jsResult) {
		List<Quotation> list = new ArrayList<>();
//		List<String> strList = new ArrayList<>();
		try {
			if(jsResult != null) {
				String[] lines = ReplaceUtil.replaceAllSpace(jsResult).split(FH);
				for(int i=0; i<secCodes.length; i++) {
					String line = lines[i];
					String code = secCodes[i];
					String data = line.substring(line.indexOf(SYH), line.lastIndexOf(SYH));
					if(secType == SecType.f) {
						list.add(convertFutureQuotation(code, data));
					} else {
						list.add(convertStockQuotation(code, data));
					}
				}
			}
		} catch (Exception e) {
			StaticLog.error("error convertToQuotation: {}", jsResult);
			StaticLog.error(e);
		}
		return list;
	}
	
	/**
	 * Description: 第5位为收盘价、第8为为最新价、第9位为当天结算价、第27位为最新平均价
	 */
	private static Quotation convertFutureQuotation(String secCode, String data) {
		
		//6554.600,6594.600,6507.000,6542.800,133160,872650450.400,176823.000,
		//6542.800,0.000,7179.200,5874.000,0.000,0.000,6538.000,6526.600,183162.000,
		//6541.800,1,0.000,0,0.000,0,0.000,0,0.000,0,6542.200,2,0.000,0,0.000,0,0.000,0,0.000,0,
		//2025-08-01,15:00:00,0,1,,,,,,,,,6553.398,中证1000指数期货2509
		
//		最新价: 	6542.800 	开盘价: 	6554.600 	最高价: 	6594.600 	最低价: 	6507.000
//		结算价: 	0.000 	昨结算: 	6526.600 	持仓量: 	176823.000 	成交量: 	133160
		
		//["苹果2510, 150000, 7806.000, 7827.000, 7753.000, 7758.000, 7758.000, 7760.000,
		//7758.000, 7791.000, 7828.000, 1, 32, 83749.000, 38073, 郑, 苹果, 
		//2025-08-01, 1, , , , , , , , , 7791.000, 0.000, 0, 0.000, 0, 0.000, 0, 0.000, 0, 0.000, 0, 0.000, 0, 0.000, 0, 0.000, 0]
		
//		最新价: 	7758.000 	开盘价: 	7806.000 	最高价: 	7827.000 	最低价: 	7753.000
//		结算价: 	7791.000 	昨结算: 	7828.000 	持仓量: 	83749 	成交量: 	38073
//		买  价: 	7758.000 	卖  价: 	7760.000 	买  量: 	1 	卖  量: 	32
		
		FutureTemplate ft = FutureUtils.getFutureTemplateByContractCode(secCode);
		int scale = KlineCalculateUtils.getScale(ft);
		data = data.replaceAll(SYH, "");
		String[] d = data.split(COMMA);
		
		int dtIdx,tiIdx,pIdx,oIdx,hIdx,lIdx,cIdx,aIdx,paIdx,pcIdx,hvIdx,tvIdx;
		
		Exchange ex = SecCodeUtils.getExchange(secCode);
		if(ex == Exchange.cffex) {
			dtIdx = 36; tiIdx = 37; 
			pIdx = 3; oIdx = 0; hIdx = 1; lIdx = 2; cIdx = 3; aIdx = 48;
			paIdx = 14; pcIdx = 13; hvIdx = 6; tvIdx = 4;
		} else {
			dtIdx = 17; tiIdx = 1; 
			pIdx = 8; oIdx = 2; hIdx = 3; lIdx = 4; cIdx = 8; aIdx = 27; //9 or 27
			paIdx = 10; pcIdx = 10; hvIdx = 13; tvIdx = 14;
		}
		
		String dateStr = ReplaceUtil.toPureDateFormatStr(d[dtIdx] + d[tiIdx]);
		Date quotationDate = DateUtil.parse(dateStr, DateFormat.DATE_FORMAT_SECOND);
		
		Quotation q = new Quotation();
		q.setDate(quotationDate);
		q.setExchange(ft.getExchange());
		q.setSecType(SecType.f);
		q.setSecCode(secCode);
//		q.setContractCode(secCode);
		q.setPrice(BigDecimal.valueOf(Double.valueOf(d[pIdx])).setScale(scale, RoundingMode.HALF_UP));
		q.setOpen(BigDecimal.valueOf(Double.valueOf(d[oIdx])).setScale(scale, RoundingMode.HALF_UP));
		q.setHighest(BigDecimal.valueOf(Double.valueOf(d[hIdx])).setScale(scale, RoundingMode.HALF_UP));
		q.setLowest(BigDecimal.valueOf(Double.valueOf(d[lIdx])).setScale(scale, RoundingMode.HALF_UP));
		q.setClose(BigDecimal.valueOf(Double.valueOf(d[cIdx])).setScale(scale, RoundingMode.HALF_UP));
		q.setAverage(BigDecimal.valueOf(Double.valueOf(d[aIdx])).setScale(scale, RoundingMode.HALF_UP)); //9 or 27?
		q.setPreAverage(BigDecimal.valueOf(Double.valueOf(d[paIdx])).setScale(scale, RoundingMode.HALF_UP));
		q.setPreClose(BigDecimal.valueOf(Double.valueOf(d[pcIdx])).setScale(scale, RoundingMode.HALF_UP));
		q.setHoldingVolume(BigDecimal.valueOf(Double.valueOf(d[hvIdx])).setScale(0, RoundingMode.HALF_UP));
		q.setTurnoverVolume(BigDecimal.valueOf(Double.valueOf(d[tvIdx])).setScale(0, RoundingMode.HALF_UP));
		
		TradeUnit tradeUnit = ft.getTradeUnit();
		q.setTurnoverAmount(q.getTurnoverVolume().multiply(q.getAverage()).multiply(tradeUnit.getQuantity()).setScale(2, RoundingMode.HALF_UP));
		q.setHoldingAmount(q.getHoldingVolume().multiply(q.getAverage()).multiply(tradeUnit.getQuantity()).setScale(2, RoundingMode.HALF_UP));
		q.setTurnoverRate(CalculateUtilis.calculateRate(q.getTurnoverVolume(), q.getHoldingVolume()));
		
		KlineCalculateUtils.resetHighestAndLowest(q);
//		KlineCaculateUtils.calculateAveragePrice(q);
		KlineCalculateUtils.calculateAndUpdateChangeValue(q);
		KlineCalculateUtils.calculateAndUpdateVibrateValue(q);
//		KlineCaculateUtils.calculateHoldingInfoByTurnoverRate(q, tradeUnit);
		
		return q;
	}
	
	/**
	 * Description: 第3位为收盘价、第3为为最新价
	 */
	@Deprecated
	private static Quotation convertStockQuotation(String secCode, String data) {
		
		
		//"北路智控,35.880,31.390,34.160,36.980,33.950,34.150,34.160,7157195,252935941.630,1000,34.150,4400,34.100,200,34.080,200,34.070,3100,34.050,3500,34.160,11200,34.170,2500,34.180,2600,34.190,16400,34.200,2026-05-25,16:29:00,00,D|0|0.000
		//"海菲曼,40.860,41.000,39.110,41.180,38.600,39.110,39.120,1067369,42177664.230,3753,39.110,457,39.100,24782,39.080,3300,38.880,191,38.870,1000,39.120,1253,39.130,1100,39.160,500,39.190,879,39.270,2026-05-25,15:30:01,00,26.8254,0.0000,0,8300000,B,T
		//"科创100ETF华泰柏瑞,1.790,1.790,1.850,1.857,1.788,1.850,1.852,10106900,18502546.000,5800,1.850,108200,1.849,113800,1.847,55300,1.846,130000,1.845,17300,1.852,16800,1.853,6600,1.854,24000,1.855,165900,1.856,2026-05-25,15:00:03,00,
		
		//"北路智控,35.880,31.390,34.160,36.980,33.950,34.150,34.160,7157195,252935941.630,
		//1000,34.150,4400,34.100,200,34.080,200,34.070,3100,34.050,3500,34.160,11200,
		//34.170,2500,34.180,2600,34.190,16400,34.200,2026-05-25,16:29:00,00,D|0|0.000
		
//		北路智控 最新 34.16
//		今  开： 	35.88 	成交量： 	7.16万手 	振  幅： 	9.65%
//		最  高： 	36.98 	成交额： 	2.53亿元 	换手率： 	8.16%
//		最  低： 	33.95 	总市值： 	45.12亿 	市净率： 	1.83
//		昨  收： 	31.39 	流通值： 	29.95亿 	市盈率TTM： 	33.17
//		总股本： 	1.32亿 	流通股： 	8768.98万
		
//		海菲曼 最新 39.11
//		今  开： 	40.86 	成交量： 	1.07万手 	振  幅： 	6.29%
//		最  高： 	41.18 	成交额： 	4217.77万元 	换手率： 	9.49%
//		最  低： 	38.60 	总市值： 	19.15亿 	市净率： 	3.99
//		昨  收： 	41.00 	流通值： 	4.40亿 	市盈率MRQ： 	21.73
//		总股本： 	4895.20万 	流通股： 	1124.98万
		
		//科创100ETF
		//单位净值  1.8497  涨跌幅排名  519/4224  近3月涨幅排名  635/4108  近1年涨幅排名  351/3237  近3年涨幅排名  --   数据日期：2026-5-25  
		
		
		boolean isStock = StockInfoUtils.isStock(secCode);
		String[] d = data.split(COMMA);
		
		String dateStr = ReplaceUtil.toPureDateFormatStr(d[30] + d[31]);
		Date quotationDate = DateUtil.parse(dateStr, DateFormat.DATE_FORMAT_SECOND);
		
		Quotation q = new Quotation();
//		String date = d[d.length - 3] + " " +  d[d.length - 2];
//		q.setLogDate(DateUtil.parse(date));
		q.setDate(quotationDate);
		q.setExchange(SecCodeUtils.getExchange(secCode));
		q.setSecType(isStock ? SecType.s : SecType.d);
		q.setSecCode(secCode);
		q.setName(d[0]);
		q.setPrice(BigDecimal.valueOf(Double.valueOf(d[3])));
		q.setOpen(BigDecimal.valueOf(Double.valueOf(d[1])));
		q.setHighest(BigDecimal.valueOf(Double.valueOf(d[4])));
		q.setLowest(BigDecimal.valueOf(Double.valueOf(d[5])));
		q.setClose(BigDecimal.valueOf(Double.valueOf(d[3])));
		q.setPreClose(BigDecimal.valueOf(Double.valueOf(d[2])));
		q.setTurnoverVolume(BigDecimal.valueOf(Long.valueOf(d[8])).divide(YB, 0, RoundingMode.HALF_UP));
		q.setTurnoverAmount(BigDecimal.valueOf(Double.valueOf(d[9])));
		Kline lk = LastKlineUtil.getLastDayKLine(q.getExchange(), Period.d, q.getSecCode());
		if(lk != null) {
			q.setPreAverage(lk.getAverage());
			q.setHoldingVolume(lk.getHoldingVolume());
			q.setHoldingAmount(lk.getHoldingAmount());
		} else {
			q.setPreAverage(q.getPreClose());
			q.setHoldingVolume(q.getTurnoverVolume());
			q.setHoldingAmount(q.getTurnoverAmount());
		}
		q.setTurnoverRate(CalculateUtilis.calculateRate(q.getTurnoverVolume(), q.getHoldingVolume()));
		
		BigDecimal hl = q.getHighest().add(q.getLowest());
		int scale = hl.scale();
		q.setMiddle(hl.divide(AppConstant.TWO, scale, RoundingMode.DOWN));
		
		KlineCalculateUtils.calculateAveragePrice(q);
		KlineCalculateUtils.calculateAndUpdateChangeValue(q);
		KlineCalculateUtils.calculateAndUpdateVibrateValue(q);
		
//		KlineCaculateUtils.calculateHoldingInfoByTurnoverRate(q);
		
		
		return q;
	}
	
//	public static List<Quotation> getLastFutureQuotation(List<String> secCodes) {
//		if(CollUtil.isEmpty(secCodes)) {
//			return Collections.emptyList();
//		}
//		return getLastFutureQuotation(secCodes.toArray(new String[secCodes.size()]));
//	}
	
	public static List<Quotation> getLastFutureQuotation(String[] secCodes) {
		
		//"nf_AU2404,nf_RM2405,nf_OI2405,nf_rm2405";
		if(secCodes == null || secCodes.length == 0) {
			return Collections.emptyList();
		}
		
		StringBuffer params = new StringBuffer();
		int last = secCodes.length - 1;
		for(int i=0; i<secCodes.length; i++) {
			params.append(SINA_PREFIX + secCodes[i].toUpperCase());
			if(i < last) {
				params.append(COMMA);
			}
		}
		return getLastFutureQuotation(secCodes, params.toString());
	}
	
	public static List<Quotation> getLastFutureQuotation(String[] secCodes, String secCodesParams) {
		
		//secCodesParams --> "nf_AU2404,nf_RM2405,nf_OI2405,nf_rm2405";
		return convertToQuotation(SecType.f, secCodes, reqQuotationBySinaApi(secCodesParams));
	}
	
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
				params.append(COMMA);
			}
		}
		
		return convertToQuotation(SecType.s, secCodes, reqQuotationBySinaApi(params.toString()));
		
	}
	
	public static List<Quotation>  getLastFutureQuotation(String secCodeArr) {
		
		return getLastFutureQuotation(secCodeArr.split(COMMA));
	}
	
	public static List<Quotation>  getLastStockQuotation(String secCodeArr) {
		
		return getLastStockQuotation(secCodeArr.split(COMMA));
	}

}

