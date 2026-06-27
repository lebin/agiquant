/**
 * Project Name: tsquant-base-data
 * File Name: SohutUtils.java
 * Package Name: cn.tsquant.invest.data.utils
 * Date: 2026/06/07 18:32:09 +0800
 * Copyright (c) 2022-2026,  LIEBIN ZHENG All Rights Reserved.
 * Company_cn: 天时量化（深圳）科技有限公司
 * Company_en: Tian Shi Quantification (Shenzhen) Technology Co., Ltd
 */

package cn.tsquant.invest.data.utils;

import static cn.tsquant.core.constant.AppConstant.WF1;

import java.math.BigDecimal;
import java.math.RoundingMode;
import java.util.ArrayList;
import java.util.Date;
import java.util.List;

import cn.hutool.core.date.DatePattern;
import cn.hutool.core.date.DateUtil;
import cn.hutool.http.HttpUtil;
import cn.tsquant.core.constant.AppConstant;
import cn.tsquant.core.enums.Exchange;
import cn.tsquant.core.enums.SecType;
import cn.tsquant.core.utils.TradeDayUtil;
import cn.tsquant.model.data.Quotation;

/**
 * Description: 获取股指最新报价. <br/>
 * 
 * <br/>
 * Date: 2026/06/07 18:32:09 <br/>
 * @author liebin.zheng
 */
public class SohuUtils {
	
	public static final String ZS_QUOTE_URL = "https://q.stock.sohu.com/zs/zs-2.html";
	
	public static List<Quotation> getAllZsRealQuotation() {
		
		List<Quotation> zsQList = new ArrayList<>();
		String datas = HttpUtil.get(ZS_QUOTE_URL);
		String prefix = "['indexlist',";
		int prefixLen = prefix.length();
		if(datas.contains(prefix)) {
			int start = datas.indexOf(prefix) + prefixLen;
			int end = datas.indexOf("']])") + 1;
			datas = datas.substring(start, end);
			String[] arr = datas.split("],");
			for(String item : arr) {
				item = item.replaceAll("'", "").replaceAll("\\[", "");
				String[] d = item.split(",");
//				股票代码 	股票名称 	 当前价  涨跌额  涨跌幅  现手  总手  成交金额   换手率    今低-今高   今开盘   昨收盘
//				zs_000001,上证指数,4027.74,-30.04,-0.74%,556043,662918577,136388787,--,4015.06,4078.93,4044.83,4058
//				Console.log("{} {} c:{}, o:{}, h:{}, l:{}, pc:{}, v:{}, amt:{}",
//						d[0], d[1], d[2], d[11], d[10], d[9], d[12], d[6], d[7]);
				Quotation q = new Quotation();
				Date lastTradeDate = TradeDayUtil.getLastTradeDayCloseTime();
				String dateStr = DateUtil.format(lastTradeDate, DatePattern.PURE_DATE_FORMATTER);
				q.setDate(lastTradeDate);
				q.setDateStr(dateStr);
				q.setExchange(Exchange.idx);
				q.setSecType(SecType.i);
				q.setSecCode(d[0]);
				q.setName(d[1]);
				q.setPrice(BigDecimal.valueOf(Double.valueOf(d[2])));
				q.setOpen(BigDecimal.valueOf(Double.valueOf(d[11])));
				q.setHighest(BigDecimal.valueOf(Double.valueOf(d[10])));
				q.setLowest(BigDecimal.valueOf(Double.valueOf(d[9])));
				q.setClose(BigDecimal.valueOf(Double.valueOf(d[2])));
				q.setPreClose(BigDecimal.valueOf(Double.valueOf(d[12])));
				q.setTurnoverVolume(BigDecimal.valueOf(Long.valueOf(d[6])));
				q.setTurnoverAmount(BigDecimal.valueOf(Double.valueOf(d[7])).divide(WF1, 0, RoundingMode.HALF_UP));
				
				q.setChangeValue(q.getClose().subtract(q.getPreClose()));
				q.setVibrateValue(q.getHighest().subtract(q.getLowest()));
				
				BigDecimal hl = q.getHighest().add(q.getLowest());
				int scale = hl.scale();
				q.setMiddle(hl.divide(AppConstant.TWO, scale, RoundingMode.DOWN));
//				Console.log(q);
				
				q.setAverage(q.getHighest().add(q.getLowest()).add(q.getOpen()).add(q.getClose())
						.divide(AppConstant.FOUR, 2, RoundingMode.UP));
				
				zsQList.add(q);
			}
		}
		
		return zsQList;
	}

}

